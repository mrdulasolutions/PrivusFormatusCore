# SPDX-License-Identifier: Apache-2.0
import contextlib
import unittest
from uuid import uuid4
from formatus_core.assurance import Case, compare
from formatus_core.protocol import Policy, Profile, project


def cases(group, n):
    return [Case(f"{group}{i}", f"{group}{i}", {} if i < 4 else {"n":i}, i < 4)
            for i in range(n)]


class Runtime:
    @contextlib.contextmanager
    def open_model(self, *, trained):
        def predict(text):
            question = text.split()[-1]
            index = int(question[1:])
            if index < 4:
                return {}
            if trained and question.startswith("H") and "Reference" not in text:
                return {}
            return {"n":index}
        yield predict


class Assurance(unittest.TestCase):
    def run_suite(self, **options):
        settings = dict(runtime=Runtime(), diagnostics=cases("D",8), heldout=cases("H",16),
                        retrieve=lambda _: "Rule", grade=lambda result,label: result==label,
                        require_weights=True)
        return compare(**(settings | options))

    def test_no_adaptation_on_holdout(self):
        report = self.run_suite()
        self.assertEqual(len(report["heldout"]),4)
        self.assertEqual(report["selected_on_diagnostics"],"tuned")
        self.assertTrue(report["heldout"]["tuned_rag"]["passed_gate"])
        self.assertEqual(report["heldout"]["tuned"]["regressions"],12)
        self.assertIsNone(report["recommendation"])
        self.assertFalse(report["publication_authorized"])

    def test_automatic_route_prefers_base_on_tie(self):
        self.assertEqual(self.run_suite(require_weights=False)["recommendation"],"base")

    def test_leakage(self):
        self.assertRaises(ValueError,self.run_suite,diagnostics=cases("H",8))

    def test_retrieval_cannot_fall_back(self):
        self.assertRaises(ValueError,self.run_suite,retrieve=lambda _: "")

    def test_cancel(self):
        def stop():
            raise InterruptedError
        self.assertRaises(InterruptedError,self.run_suite,check=stop)


class Protocol(unittest.TestCase):
    def test_standalone(self):
        self.assertRaises(PermissionError,project,Policy(1),uuid4(),{},enrolled=True)
        self.assertRaises(ValueError,Policy,1,Profile.OFFLINE,frozenset({"system"}))

    def test_allowlist(self):
        for name in ("prompt","secret","command","source","messages","dataset","weights"):
            self.assertRaises(ValueError,Policy,1,Profile.ISOLATED,frozenset({name}))

    def test_isolated(self):
        policy = Policy(3,Profile.ISOLATED,frozenset({"system"}))
        self.assertRaises(PermissionError,project,policy,uuid4(),{"system":"macos"})
        self.assertRaises(PermissionError,project,policy,uuid4(),{"source":"file"},enrolled=True)
        self.assertRaises(ValueError,project,policy,uuid4(),{"system":"arbitrary data"},enrolled=True)
        self.assertEqual(project(policy,uuid4(),{"system":"macos"},enrolled=True)["delivery"],"client-pull")

    def test_transfer(self):
        policy = Policy(3,Profile.TRANSFER,frozenset({"assurance"}))
        self.assertEqual(project(policy,uuid4(),{"assurance":"experimental"})["delivery"],"bundle")
