import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from store import connect, freshness_ranking, latest_runs, save_results


def sample(url, ok=True, latency=12.5, block=100, age=3.0):
    return {
        "url": url,
        "ok": ok,
        "latency_ms": latency,
        "block": block,
        "age_s": age,
        "error": None if ok else "timeout",
        "samples": 3,
    }


class StoreTests(unittest.TestCase):
    def setUp(self):
        self.connection = connect(":memory:")

    def tearDown(self):
        self.connection.close()

    def test_latest_run_wins(self):
        save_results(self.connection, [sample("http://a", latency=10.0)])
        save_results(self.connection, [sample("http://a", latency=20.0)])
        rows = latest_runs(self.connection)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["latency_ms"], 20.0)

    def test_freshness_ranking_skips_failed_endpoints(self):
        save_results(
            self.connection,
            [sample("http://a", age=9.0), sample("http://b", ok=False, age=None)],
        )
        ranking = freshness_ranking(self.connection)
        self.assertEqual([row["url"] for row in ranking], ["http://a"])

    def test_recorded_at_is_iso_timestamp(self):
        save_results(self.connection, [sample("http://a")])
        row = self.connection.execute("SELECT recorded_at FROM runs").fetchone()
        self.assertIn("T", row["recorded_at"])

    def test_save_results_returns_row_count(self):
        written = save_results(
            self.connection,
            [sample("http://a"), sample("http://b", latency=30.0)],
        )
        self.assertEqual(written, 2)
        total = self.connection.execute("SELECT COUNT(*) FROM runs").fetchone()[0]
        self.assertEqual(total, 2)


if __name__ == "__main__":
    unittest.main()
