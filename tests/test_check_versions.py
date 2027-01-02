import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


TOOLS_DIR = Path(__file__).resolve().parents[1] / "tools"
sys.path.insert(0, str(TOOLS_DIR))
import check_versions


def warninglist(version, entries, **fields):
    return {"name": "Example", "version": version, "list": entries, **fields}


class CheckTest(unittest.TestCase):
    def test_changed_entries_need_a_higher_version(self):
        old = warninglist(20261210, ["a.example", "b.example"])

        self.assertIn(
            "still 20261210",
            check_versions.check(old, warninglist(20261210, ["a.example"])),
        )
        self.assertIsNone(
            check_versions.check(old, warninglist(20261211, ["a.example"]))
        )

    def test_changed_type_needs_a_higher_version(self):
        old = warninglist(20261210, ["a.example"], type="string")
        new = warninglist(20261210, ["a.example"], type="hostname")

        self.assertIn("still 20261210", check_versions.check(old, new))

    def test_same_entries_do_not_need_a_new_version(self):
        old = warninglist(20261210, ["b.example", "a.example", "b.example"])
        new = warninglist(20261210, ["a.example", "b.example"])

        self.assertIsNone(check_versions.check(old, new))

    def test_version_must_not_go_down(self):
        # 26081010 (YYMMDDHH) is a higher number than 20260810 (YYYYMMDD)
        old = warninglist(26081010, ["a.example"])

        self.assertIn(
            "went down", check_versions.check(old, warninglist(20260810, ["a.example"]))
        )


class CheckRepositoryTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.repo = Path(tmp.name)
        patcher = patch.object(check_versions, "REPO_DIR", self.repo)
        patcher.start()
        self.addCleanup(patcher.stop)

        self.git("init", "-q")
        for name in ("stale", "bumped", "removed", "untouched"):
            self.write(name, warninglist(1, ["a.example"]))
        self.commit()

    def git(self, *args):
        subprocess.run(["git", *args], cwd=self.repo, check=True)

    def commit(self):
        self.git("add", ".")
        self.git(
            "-c", "user.name=test", "-c", "user.email=test@example.com",
            "-c", "commit.gpgsign=false", "commit", "-q", "-m", "test",
        )

    def write(self, name, content):
        path = self.repo / "lists" / name / "list.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(content))

    def test_reports_only_lists_changed_without_a_new_version(self):
        self.write("stale", warninglist(1, ["b.example"]))
        self.write("bumped", warninglist(2, ["b.example"]))
        self.write("new", warninglist(1, ["b.example"]))
        (self.repo / "lists" / "removed" / "list.json").unlink()

        self.assertEqual(
            list(check_versions.check_repository("HEAD")),
            ["lists/stale/list.json: content changed but the version is still 1"],
        )

    def test_ignores_a_list_that_was_not_valid_json(self):
        (self.repo / "lists" / "stale" / "list.json").write_text("{")
        self.commit()
        self.write("stale", warninglist(1, ["a.example"]))

        self.assertEqual(list(check_versions.check_repository("HEAD")), [])

    def test_ignores_what_the_base_changed_later(self):
        self.git("checkout", "-q", "-b", "later")
        self.write("bumped", warninglist(2, ["b.example"]))
        self.commit()
        self.git("checkout", "-q", "-")

        self.assertEqual(list(check_versions.check_repository("later")), [])


if __name__ == "__main__":
    unittest.main()
