"""Offline-only checks using fake charges and temporary receipts."""
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from paper_experiments.thematic_matrix_r4_20261213 import qwen4_run as run


def fake_reply(amount, name="Darkbloom"):
    return SimpleNamespace(status_code=200,json=lambda:dict(
        model=run.MODEL,provider=name,choices=[dict(message={})],usage=dict(cost=amount)))


class BudgetTests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder=Path(temp.name)
        self.items=[("one",{"messages":["first"]}),("two",{"messages":["second"]})]
        self.cases=dict(self.items)
        block=patch("socket.socket.connect",side_effect=AssertionError("No network"))
        block.start()
        self.addCleanup(block.stop)

    def test_resume(self):
        send=Mock(return_value=fake_reply("0.007"))
        run.process(self.folder,self.cases,self.items,send)
        run.process(self.folder,self.cases,self.items,send)
        self.assertEqual(send.call_count,2)
        self.assertEqual(run.progress(self.folder,self.cases)[1],run.Decimal("0.014"))

    def test_budget(self):
        send=Mock(return_value=fake_reply("0.008"))
        with patch.object(run,"LIMIT",run.RESERVE):
            with self.assertRaisesRegex(RuntimeError,"Budget stop"):
                run.process(self.folder,self.cases,self.items,send)
        self.assertEqual(send.call_count,1)

    def test_uncertain_call(self):
        send=Mock(side_effect=TimeoutError)
        with self.assertRaises(TimeoutError):
            run.process(self.folder,self.cases,self.items,send)
        with self.assertRaisesRegex(RuntimeError,"Unconfirmed"):
            run.process(self.folder,self.cases,self.items,send)
        self.assertEqual(send.call_count,1)

    def test_missing_cost(self):
        send=Mock(return_value=fake_reply(None))
        with self.assertRaises(ArithmeticError):
            run.process(self.folder,self.cases,self.items,send)
        self.assertEqual(send.call_count,1)

    def test_bad_provider(self):
        reply = fake_reply("0.001").json()
        reply["provider"] = "Other"
        with self.assertRaisesRegex(RuntimeError, "provider"):
            run.cost(dict(status=200, response=reply, settings=run.SETTINGS, quantization="int4"))

    def test_reasoning(self):
        reply = fake_reply("0.001").json()
        reply["usage"]["completion_tokens_details"] = {"reasoning_tokens": 1}
        with self.assertRaisesRegex(RuntimeError, "reasoning"):
            run.cost(dict(status=200, response=reply, settings=run.SETTINGS, quantization="int4"))

    @staticmethod
    def limited(name="Darkbloom", **extra):
        metadata = dict(provider_name=name, provider_error_code="rate_limit_exceeded",
                        retry_after_seconds=2)
        return SimpleNamespace(status_code=429, headers={"Retry-After": "20"},
                               json=lambda: dict(error=dict(code=429, metadata=metadata), **extra))

    @patch("time.sleep")
    def test_limit_resume(self, sleep):
        send = Mock(side_effect=[fake_reply("0.001"), self.limited(), self.limited(), fake_reply("0.002")])
        run.attempt(self.folder, "one", self.cases["one"], send)
        (self.folder/"one.pending").unlink()
        run.attempt(self.folder, "two", self.cases["two"], send)
        run.process(self.folder, self.cases, self.items, send)
        run.process(self.folder, self.cases, self.items, send)
        self.assertEqual(send.call_count, 4)
        self.assertEqual(len(run.rejected(self.folder,self.cases)["two"]), 2)
        self.assertEqual([x.args[0] for x in sleep.call_args_list], [20,30])
        self.assertEqual(run.progress(self.folder,self.cases)[1], run.Decimal("0.003"))

    @patch("time.sleep")
    def test_bounded_retries(self, sleep):
        send = Mock(side_effect=[self.limited()]*7 + [self.limited("Chutes")]*3)
        for _ in range(2):
            with self.assertRaisesRegex(RuntimeError, "retry limit"):
                run.process(self.folder, self.cases, self.items, send)
        self.assertEqual(send.call_count, run.PRIMARY_ATTEMPTS + run.BACKUP_ATTEMPTS)

    def test_limit_with_usage_stops(self):
        send = Mock(return_value=self.limited(usage={"cost": 0.0001}))
        with self.assertRaisesRegex(RuntimeError, "HTTP 429"):
            run.process(self.folder, self.cases, self.items, send)
        self.assertEqual(send.call_count, 1)

    def test_reserve_persists(self):
        send = Mock(return_value=self.limited())
        with patch.object(run, "LIMIT", run.RESERVE):
            for _ in range(2):
                with self.assertRaisesRegex(RuntimeError, "Budget stop"):
                    run.process(self.folder, self.cases, self.items, send)
        self.assertEqual(send.call_count, 1)

    @staticmethod
    def gateway(**extra):
        return SimpleNamespace(status_code=502, json=lambda: dict(
            error=dict(code=502, metadata=dict(provider_name="Darkbloom")), **extra))

    @patch("time.sleep")
    def test_gateway_resume(self, sleep):
        send = Mock(side_effect=[self.gateway(), self.gateway(), self.gateway(),
                                 fake_reply("0.001"), fake_reply("0.002")])
        run.attempt(self.folder, "one", self.cases["one"], send)
        run.process(self.folder, self.cases, self.items, send)
        run.process(self.folder, self.cases, self.items, send)
        bodies = [call.args[0] for call in send.call_args_list]
        self.assertTrue(all(b["provider"]["only"] == ["darkbloom/int4"]
                            and b["provider"]["allow_fallbacks"] is False for b in bodies))
        self.assertTrue(all(b["reasoning"] == {"effort":"none"} for b in bodies))
        self.assertEqual([b["messages"] for b in bodies], [["first"]]*4 + [["second"]])
        self.assertEqual(run.reserved(run.rejected(self.folder,self.cases)), run.Decimal("0.093"))
        self.assertEqual(run.progress(self.folder,self.cases)[1], run.Decimal("0.003"))

    def test_gateway_id_stops(self):
        send = Mock(return_value=self.gateway(id="gen-test"))
        with self.assertRaisesRegex(RuntimeError, "HTTP 502"):
            run.process(self.folder, self.cases, self.items, send)
        self.assertEqual(send.call_count, 1)

    @patch("time.sleep")
    def test_gateway_budget(self, sleep):
        send = Mock(return_value=self.gateway())
        with patch.object(run,"LIMIT",run.Decimal("0.120")):
            with self.assertRaisesRegex(RuntimeError,"Budget stop"):
                run.process(self.folder, self.cases, self.items, send)
        self.assertEqual(send.call_count, 3)

    def exhausted(self):
        for i in range(7):
            self.assertFalse(run.standby_needed(self.folder, self.cases))
            row = run.attempt(self.folder, "one", self.cases["one"], Mock(return_value=self.gateway()))
            run.archive_failure(self.folder, self.folder/"one.json", row, self.cases)
        self.assertTrue(run.standby_needed(self.folder, self.cases))

    @patch("time.sleep")
    def test_standby_and_return_to_primary(self, sleep):
        self.exhausted()
        send = Mock(side_effect=[self.limited("Chutes"), fake_reply("0.001", "Chutes"), fake_reply("0.002")])
        run.process(self.folder, self.cases, self.items, send)
        self.assertFalse(run.standby_needed(self.folder, self.cases))
        run.process(self.folder, self.cases, self.items, send)
        bodies = [call.args[0] for call in send.call_args_list]
        self.assertEqual([b["provider"]["only"] for b in bodies],
                         [["chutes/fp4"], ["chutes/fp4"], ["darkbloom/int4"]])
        self.assertTrue(all(b["reasoning"] == {"effort":"none"} for b in bodies))
        self.assertEqual([b["messages"] for b in bodies], [["first"], ["first"], ["second"]])
        self.assertEqual(run.reserved(run.rejected(self.folder,self.cases)), run.Decimal("0.254"))
        self.assertEqual(run.progress(self.folder,self.cases)[1], run.Decimal("0.003"))
        events = [json.loads(line) for line in (self.folder/"provider-events.jsonl").read_text().splitlines()]
        self.assertEqual(len(events), 4)
        self.assertEqual(events[-1]["reported_provider"], "Chutes")
        self.assertEqual(events[-1]["requested_quantization"], "fp4")
        self.assertEqual(events[-1]["custom_id"], "one")

    def test_fallback_budget(self):
        self.exhausted()
        send = Mock()
        with patch.object(run,"LIMIT",run.Decimal("0.253")):
            with self.assertRaisesRegex(RuntimeError, "Budget stop"):
                run.process(self.folder,self.cases,self.items,send)
        send.assert_not_called()

    def test_no_fallback_on_unknown_attempt(self):
        (self.folder/"one.pending").touch()
        with self.assertRaisesRegex(RuntimeError,"Unconfirmed"):
            run.standby_needed(self.folder,self.cases)
