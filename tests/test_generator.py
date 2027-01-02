import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


TOOLS_DIR = Path(__file__).resolve().parents[1] / "tools"
sys.path.insert(0, str(TOOLS_DIR))
import generator


class WriteToFileVersionTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "list.json"
        patcher = patch.object(
            generator, "get_abspath_list_file", return_value=str(self.path)
        )
        patcher.start()
        self.addCleanup(patcher.stop)

    def write(self, version, entries):
        generator.write_to_file({"version": version, "list": entries}, "example")
        return json.loads(self.path.read_text())

    def test_second_change_on_the_same_day_raises_the_version(self):
        self.write(20261210, ["a.example"])

        self.assertEqual(
            self.write(20261210, ["b.example"]),
            {"version": 20261211, "list": ["b.example"]},
        )

    def test_change_on_a_later_day_uses_the_date(self):
        self.write(20261210, ["a.example"])

        self.assertEqual(self.write(20261217, ["b.example"])["version"], 20261217)

    def test_unchanged_list_keeps_its_version(self):
        self.write(20261210, ["a.example"])

        self.assertEqual(self.write(20261217, ["a.example"])["version"], 20261210)


if __name__ == "__main__":
    unittest.main()
