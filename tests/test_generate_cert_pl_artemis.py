import importlib.util
import sys
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from requests import HTTPError


TOOLS_DIR = Path(__file__).resolve().parents[1] / "tools"
sys.path.insert(0, str(TOOLS_DIR))
SPEC = importlib.util.spec_from_file_location(
    "generate_cert_pl_artemis", TOOLS_DIR / "generate-cert-pl-artemis.py"
)
artemis = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(artemis)

HEADING = f'<h3 id="{artemis.SECTION}">Scanner addresses</h3>'


class GenerateArtemisTest(unittest.TestCase):
    def test_only_uses_the_published_scanner_list(self):
        response = Mock(text=f"""
            <ul><li>198.51.100.1</li></ul>
            {HEADING}
            <p>Source addresses:</p>
            <ul><li>2001:0db8::1</li><li>192.0.2.3</li><li>192.0.2.3</li></ul>
            <h3>Other systems</h3>
            <ul><li>198.51.100.2</li></ul>
        """)
        with patch.object(artemis.requests, "get", return_value=response) as get, patch.object(
            artemis, "write_to_file"
        ) as write:
            artemis.main()

        get.assert_called_once_with(artemis.SOURCE, timeout=30)
        write.assert_called_once()
        warninglist, destination = write.call_args.args
        self.assertEqual(destination, "cert_pl-artemis-scanning")
        self.assertEqual(warninglist["list"], ["192.0.2.3", "2001:db8::1"])
        self.assertEqual(warninglist["category"], "known")

    def test_invalid_source_leaves_the_warning_list_untouched(self):
        for html in (
            "<ul><li>192.0.2.3</li></ul>",
            f"{HEADING}<h3>Other systems</h3><ul><li>192.0.2.3</li></ul>",
            f"{HEADING}<ul></ul>",
            f"{HEADING}<ul><li>192.0.2.3</li><li>invalid</li></ul>",
        ):
            with self.subTest(html=html), patch.object(
                artemis.requests, "get", return_value=Mock(text=html)
            ), patch.object(artemis, "write_to_file") as write:
                with self.assertRaises(ValueError):
                    artemis.main()
                write.assert_not_called()

    def test_http_failure_leaves_the_warning_list_untouched(self):
        response = Mock()
        response.raise_for_status.side_effect = HTTPError("503 Service Unavailable")
        with patch.object(artemis.requests, "get", return_value=response), patch.object(
            artemis, "write_to_file"
        ) as write:
            with self.assertRaises(HTTPError):
                artemis.main()
            write.assert_not_called()
