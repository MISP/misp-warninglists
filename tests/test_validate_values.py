import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


TOOLS_DIR = Path(__file__).resolve().parents[1] / "tools"
sys.path.insert(0, str(TOOLS_DIR))

import validate_values  # noqa: E402

SPEC = importlib.util.spec_from_file_location(
    "generate_publicdns", TOOLS_DIR / "generate-publicdns.py"
)
generate_publicdns = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(generate_publicdns)


class HostnameValidationTest(unittest.TestCase):
    def check(self, values):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "list.json"
            path.write_text(json.dumps({"type": "hostname", "list": values}), encoding="utf-8")
            return list(validate_values.validate_file(path))

    def test_valid_hostnames(self):
        self.assertEqual(
            self.check(["example.org", ".example.org", "example.org.", "a_b.example.org", "1.2.-rev.example.org"]), []
        )

    def test_invalid_hostnames(self):
        for value in ["two words", "10.0.0.0/24.example.org", "a,b.example.org", "example.org\\ ", "a..b", "https://example.org"]:
            with self.subTest(value=value):
                self.assertEqual(len(self.check([value])), 1)


class PublicDnsTest(unittest.TestCase):
    def test_invalid_hostname_is_skipped_but_ip_is_kept(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "nameservers.csv"
            source.write_text(
                "192.0.2.1,dns.example.org.,,,,,,\n192.0.2.2,192.0.2.0/24.example.org.,,,,,,\n", encoding="utf-8"
            )
            with patch.object(generate_publicdns, "get_abspath_source_file", return_value=source):
                ipv4, _, hostnames = generate_publicdns.get_lists_publidns("nameservers.csv")
        self.assertEqual(hostnames, ["dns.example.org"])
        self.assertIn("192.0.2.2", ipv4)


if __name__ == "__main__":
    unittest.main()
