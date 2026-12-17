"""Simulate local failures and resumption without invoking LM Studio."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch, MagicMock

from paper_experiments.thematic_matrix_r4_20261213 import qwen4_local as run


def answer():
    return dict(model=run.MODEL, choices=[dict(message=dict(content="{}"))])


class OvernightTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        self.index = {"items":{"one":["a","b"]}}
        self.body = {"messages":[{"role":"user","content":"test"}]}
        self.enterContext(patch.multiple(run, OUT=root, RAW=root, STATE=root.parent/(root.name+".state")))
        self.addCleanup(run.STATE.unlink, missing_ok=True)
        self.enterContext(patch("socket.socket.connect",side_effect=AssertionError("No network")))
        self.enterContext(patch.object(run.inputs,"staged",return_value=[("one",self.body)]))
        self.enterContext(patch.object(run,"log"))
        self.sleep = self.enterContext(patch.object(run.time,"sleep"))
        self.client = self.enterContext(patch.object(run,"session"))
        self.restart = self.enterContext(patch.object(run,"restart_listener"))
        self.meta = {"quantization":{"name":"Q4_K_S"}}

    def test_disconnect_resume(self):
        with patch.object(run,"ensure_model",side_effect=[run.requests.ConnectionError()]*3+[self.meta]), \
                patch.object(run,"call",return_value=answer()) as send:
            run.drive(self.index)
            run.drive(self.index)
            self.assertEqual(send.call_count,1)
            self.assertEqual(self.restart.call_count,1)
            self.assertEqual(self.client.call_count,4)
            self.assertEqual([x.args[0] for x in self.sleep.call_args_list],[10,20,40])
            body=send.call_args.args[2]
            self.assertEqual(body["messages"][:-1],self.body["messages"])
            self.assertEqual(body["messages"][-1],run.PREFILL)
            self.assertEqual(body["reasoning_effort"],"none")
            self.assertNotIn("provider",body)

    def test_recover_engine(self):
        with patch.object(run,"ensure_model",return_value=self.meta) as ensure, \
                patch.object(run,"call",side_effect=[run.LinkError("HTTP 502")]*3+[answer()]):
            run.drive(self.index)
            self.assertEqual(sum(call.kwargs["reload_model"] for call in ensure.call_args_list),1)
            self.assertEqual(run.completed(self.index),{"one"})

    def test_timeout(self):
        with patch.object(run,"ensure_model",return_value=self.meta) as ensure, \
                patch.object(run,"call",side_effect=[run.requests.Timeout()]*3+[answer()]):
            run.drive(self.index)
            self.assertFalse(any(call.kwargs["reload_model"] for call in ensure.call_args_list))

    def test_load_only_selected_model(self):
        model = dict(key=run.MODEL,loaded_instances=[])
        loaded = dict(model,loaded_instances=[dict(id=run.MODEL,config=dict(context_length=132096))])
        with patch.object(run,"catalog",side_effect=[model,loaded]), patch.object(run,"call") as call:
            run.ensure_model(MagicMock())
            self.assertEqual(call.call_args.args[1],"/api/v1/models/load")
            self.assertEqual(call.call_args.args[2]["model"],run.MODEL)

    def test_wrong_model_or_thinking(self):
        for response in (dict(answer(),model="other"),dict(answer(),choices=[dict(message=dict(content="<think>test"))])):
            with self.assertRaises(RuntimeError):
                run.verify_reply(response)
