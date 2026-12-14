"""Offline synthetic checks for the public in-memory ledger."""

import unittest

from example import A, B
from lab.__main__ import lesson
from lab.store import COST_CATEGORIES, LABOR_CATEGORIES, Store


class LedgerTests(unittest.TestCase):
    def setUp(self):
        self.book = self.enter_book()
        self.task = self.book.add_task("lesson", "One lesson", "Review the draft", ["timing"])

    def enter_book(self):
        book = Store()
        self.addCleanup(book.__exit__, None, None, None)
        return book

    def attempt(self, status="completed"):
        run = self.book.start_run(self.task)
        self.book.finish_run(run, status=status, result={"artifact_exists": True})
        return run

    def review(self, run, passed=True):
        return self.book.review(run, verdict="pass" if passed else "fail",
                                checks=[passed], reviewer="reviewer", note="fixture")

    def test_duplicate_does_not_create_an_attempt(self):
        seen = lesson((B, A, B))
        self.assertEqual(seen["reviews"], {"A": "fail", "B": "pass"})
        report, = seen["summary"]
        self.assertEqual((report["attempts"], report["qualified_tasks"]), (2, 1))
        self.assertIsNone(report["full_cost_per_qualified_task_usd"])

    def test_conflicting_reports_are_held_before_scoring(self):
        seen = lesson((A, B, B._replace(answer_second=10)))
        self.assertEqual(seen["reviews"]["B"], "held")
        self.assertEqual(seen["summary"][0]["qualified_tasks"], 0)

    def test_threshold_and_boolean_checks(self):
        self.assertEqual(lesson((B._replace(answer_second=13),))["reviews"]["B"], "pass")
        self.assertEqual(lesson((B._replace(answer_second=12),))["reviews"]["B"], "fail")
        self.assertEqual(lesson((B._replace(captions_match=False),))["reviews"]["B"], "fail")

    def test_completion_is_not_acceptance(self):
        run = self.attempt()
        self.assertEqual(self.book.run(run)["evidence"]["acceptance"], "pending")
        self.assertEqual(self.book.summary()[0]["qualified_tasks"], 0)
        with self.assertRaises(ValueError):
            self.review(self.attempt("partial"))
        for checks in ([False], [1], [], [True, True]):
            with self.assertRaises(ValueError):
                self.book.review(run, verdict="pass", checks=checks, note="fixture", reviewer="reviewer")

    def test_audit_receipt_is_idempotent_and_immutable(self):
        run = self.attempt()
        fields = dict(scope="artifact", ref="R1", reviewer="reviewer",
                      rule="timing", finding="verified", evidence={"seconds": 6})
        self.book.audit(run, **fields)
        self.book.audit(run, **fields)
        with self.assertRaises(ValueError):
            self.book.audit(run, **dict(fields, evidence={"seconds": 2}))
        self.assertEqual(len(self.book.run(run)["audits"]), 1)
        self.assertEqual(self.book.summary()[0]["qualified_tasks"], 0)

    def test_all_attempts_count_but_the_lesson_counts_once(self):
        # Deliberately invented units for arithmetic, not a real price schedule.
        for i in range(3):
            run = self.attempt()
            self.review(run, passed=(i != 0))
            for category in COST_CATEGORIES:
                if category in LABOR_CATEGORIES:
                    self.book.log_cost(run, category=category, minutes=1 if category == "work" else 0)
                else:
                    self.book.log_cost(run, category=category, amount=1 if category == "tool" else 0)
        self.assertIsNone(self.book.summary()[0]["full_cost_usd"])
        report, = self.book.summary(labor_per_hour=60)
        self.assertEqual(report["attempts"], 3)
        self.assertEqual(report["qualified_tasks"], 1)
        self.assertEqual(report["full_cost_per_qualified_task_usd"], "6")

    def priced_attempt(self, task, status="completed"):
        run = self.book.start_run(task)
        self.book.finish_run(run, status=status, error="stopped" if status == "failed" else None)
        for category in COST_CATEGORIES:
            if category in LABOR_CATEGORIES:
                self.book.log_cost(run, category=category, minutes=1 if category == "work" else 0)
            else:
                self.book.log_cost(run, category=category, amount=2 if category == "tool" else 0)
        return run

    def test_known_total_is_not_a_final_unit_cost_before_review(self):
        self.review(self.priced_attempt(self.task))
        other = self.book.add_task("lesson", "Next lesson", "Review the draft", ["timing"])
        pending = self.priced_attempt(other)
        report, = self.book.summary(labor_per_hour=60)
        self.assertEqual(report["full_cost_usd"], "6")
        self.assertEqual(report["qualified_tasks"], 1)
        self.assertIsNone(report["full_cost_per_qualified_task_usd"])
        self.assertEqual(report["tasks_awaiting_qualification"], 1)

        self.review(pending)
        reviewed, = self.book.summary(labor_per_hour=60)
        self.assertEqual(reviewed["tasks_awaiting_qualification"], 0)
        self.assertEqual(reviewed["full_cost_per_qualified_task_usd"], "3")

    def test_rejected_and_failed_work_remains_in_cost(self):
        self.review(self.priced_attempt(self.task))
        other = self.book.add_task("lesson", "Next lesson", "Review the draft", ["timing"])
        self.priced_attempt(other, "failed")
        self.review(self.priced_attempt(other), passed=False)
        report, = self.book.summary(labor_per_hour=60)
        self.assertEqual(report["tasks_awaiting_qualification"], 0)
        self.assertEqual(report["full_cost_per_qualified_task_usd"], "9")

    def test_pending_retries_cannot_add_a_second_qualification(self):
        self.priced_attempt(self.task)
        self.priced_attempt(self.task)
        self.assertEqual(self.book.summary()[0]["tasks_awaiting_qualification"], 1)
        self.review(self.priced_attempt(self.task))
        self.priced_attempt(self.task)
        report, = self.book.summary(labor_per_hour=60)
        self.assertEqual(report["tasks_awaiting_qualification"], 0)
        self.assertEqual(report["full_cost_per_qualified_task_usd"], "12")
        self.assertIsNone(self.book.summary()[0]["full_cost_per_qualified_task_usd"])

    def test_task_reference_does_not_accept_new_criteria(self):
        task = ("lesson", "Fixture", "Read the text", ["clear"])
        first = self.book.add_task(*task, external_id="R2")
        self.assertEqual(first, self.book.add_task(*task, external_id="R2"))
        with self.assertRaises(ValueError):
            self.book.add_task(*task[:3], ["speed"], external_id="R2")

    def test_ledger_has_no_file_and_no_implicit_approval(self):
        self.assertEqual(self.book._db.execute("PRAGMA database_list").fetchone()[2], "")
        run = self.book.start_run(self.task)
        with self.assertRaises(ValueError):
            self.review(run)
        with self.assertRaises(ValueError):
            self.book.finish_run(run, status="completed", result={"passed": "false"})
        self.assertEqual(self.book.run(run)["status"], "pending")


if __name__ == "__main__":
    unittest.main()
