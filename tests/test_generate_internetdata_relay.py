import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


TOOLS_DIR = Path(__file__).resolve().parents[1] / "tools"
sys.path.insert(0, str(TOOLS_DIR))
SPEC = importlib.util.spec_from_file_location(
    "generate_internetdata_relay", TOOLS_DIR / "generate-internetdata-relay.py"
)
relay = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(relay)

ROWS = """start_ip,end_ip,provider,confidence,last_seen
192.0.2.0,192.0.2.191,cloudflare_warp,high,2026-12-29
192.0.2.192,192.0.2.255,netskope,high,2026-12-29
2001:db8::,2001:db8::ffff,cloudflare_warp,high,2026-12-29
198.51.100.0,198.51.100.255,netskope,medium,2026-12-29
203.0.113.0,203.0.113.255,zscaler,high,2026-12-29
"""


class GenerateInternetDataRelayTest(unittest.TestCase):
    def test_keeps_sure_ranges_without_a_list_of_their_own(self):
        with tempfile.NamedTemporaryFile("w", suffix=".csv") as source:
            source.write(ROWS)
            source.flush()
            with patch.object(relay, "write_to_file") as write:
                relay.process(source.name, "internetdata-relay")

        warninglist, destination = write.call_args.args
        self.assertEqual(destination, "internetdata-relay")
        self.assertEqual(
            sorted(str(n) for n in warninglist["list"]),
            ["192.0.2.0/24", "2001:db8::/112"],
        )


if __name__ == "__main__":
    unittest.main()
