"""Offline-only checks using fake charges and temporary receipts."""
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from paper_experiments.thematic_matrix_r4_20261213 import carbon_run as run


def fake_reply(amount):
    return SimpleNamespace(status_code=200,json=lambda:dict(
        model=run.MODEL,choices=[{}],usage=dict(cost=amount)))


class BudgetTests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder=Path(temp.name)
        self.items=[("one",{}),("two",{})]
        self.cases=dict(self.items)
        block=patch("socket.socket.connect",side_effect=AssertionError("No network"))
        block.start()
        self.addCleanup(block.stop)

    def test_resume(self):
        send=Mock(return_value=fake_reply("0.07"))
        run.process(self.folder,self.cases,self.items,send)
        run.process(self.folder,self.cases,self.items,send)
        self.assertEqual(send.call_count,2)
        self.assertEqual(run.progress(self.folder,self.cases)[1],run.Decimal("0.14"))

    def test_budget(self):
        send=Mock(return_value=fake_reply("0.08"))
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
