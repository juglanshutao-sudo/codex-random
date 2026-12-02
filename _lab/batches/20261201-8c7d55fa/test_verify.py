"""Regression checks for review attribution in the batch verifier."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from verify import BATCH, inspect


class SignoffTests(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.project = self.root / "project"
        self.project.mkdir()
        self.reports = self.project / "reviews"
        self.reports.mkdir()
        project_id = f"{BATCH}-P01"
        metadata = {"project_id": project_id, "batch_id": BATCH}
        (self.project / "project.json").write_text(json.dumps(metadata))
        (self.project / "README.md").write_text("Experiment")
        (self.project / "result.txt").write_text("42")
        self.revision = "abcde01234" * 4
        reviews = []
        for role in ("question", "method", "reproduction"):
            agent = "/root/" + role
            report = f"reviews/{role}.md"
            (self.project / report).write_text(f"{agent} reviewed {self.revision}.\n")
            reviews.append(dict(role=role, agent=agent, commit=self.revision,
                                report=report, result="pass"))
        self.row = dict(slot="P01", project_id=project_id, path="project", status="accepted",
                        owner="/root/author", research=True, evidence=["result.txt"],
                        demand=None, reviews=reviews)

    def test_accepts_distinct_attributed_reports(self):
        self.assertTrue(inspect(self.row, self.root, history=False))

    def test_accepts_separate_retest_by_the_same_reviewer(self):
        earlier = self.row["reviews"][0]
        retest = dict(earlier, report="reviews/retest.md")
        self.row["reviews"].append(retest)
        (self.project / retest["report"]).write_text(f"Retested by {retest['agent']} at {self.revision}")
        self.assertTrue(inspect(self.row, self.root, history=False))

    def test_rejects_alias_for_same_report(self):
        (self.reports / "question.md").write_text(f"/root/question and /root/method {self.revision}")
        self.row["reviews"][1]["report"] = "reviews/../reviews/question.md"
        with self.assertRaises(ValueError):
            inspect(self.row, self.root, history=False)

    def test_rejects_same_text_at_different_paths(self):
        contents = f"/root/question and /root/method at {self.revision}\nDetails\n"
        (self.reports / "question.md").write_bytes(contents.encode())
        (self.reports / "method.md").write_bytes(contents.replace("\n", "\r\n").encode())
        with self.assertRaises(ValueError):
            inspect(self.row, self.root, history=False)

    def test_rejects_different_or_longer_reviewer_id(self):
        for agent in ("/root/other", "/root/method_helper", "/root/method/assistant"):
            with self.subTest(agent=agent):
                (self.reports / "method.md").write_text(f"{agent} at {self.revision}")
                with self.assertRaises(ValueError):
                    inspect(self.row, self.root, history=False)

    def test_rejects_missing_or_embedded_commit(self):
        for revision in (self.revision[:12], "c" + self.revision, self.revision + "2"):
            with self.subTest(revision=revision):
                (self.reports / "method.md").write_text(f"/root/method at {revision}")
                with self.assertRaises(ValueError):
                    inspect(self.row, self.root, history=False)


if __name__ == "__main__":
    unittest.main()
