import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from probe import ProbeError, _hex_to_int, probe_endpoint, read_endpoints


class HexQuantityTests(unittest.TestCase):
    def test_reads_hex_block_number(self):
        self.assertEqual(_hex_to_int("0x1b4"), 436)

    def test_rejects_decimal_strings(self):
        with self.assertRaises(ProbeError):
            _hex_to_int("436")

    def test_rejects_none(self):
        with self.assertRaises(ProbeError):
            _hex_to_int(None)


class EndpointFileTests(unittest.TestCase):
    def test_skips_comments_blanks_and_duplicates(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "endpoints.txt"
            path.write_text("# local\nhttp://a\n\nhttp://a\nhttp://b\n", encoding="utf-8")
            self.assertEqual(read_endpoints(path), ["http://a", "http://b"])

    def test_empty_file_returns_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "endpoints.txt"
            path.write_text("\n\n", encoding="utf-8")
            self.assertEqual(read_endpoints(path), [])


class FailedProbeTests(unittest.TestCase):
    def test_unreachable_endpoint_reports_error(self):
        result = probe_endpoint("http://127.0.0.1:9", samples=1, timeout=0.5)
        self.assertFalse(result["ok"])
        self.assertIsNone(result["latency_ms"])
        self.assertTrue(result["error"])


if __name__ == "__main__":
    unittest.main()
