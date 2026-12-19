import csv
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from tools.arvan_data_audit import audit_csv


class DataAuditTests(unittest.TestCase):
    def write_csv(self, rows):
        temp = tempfile.NamedTemporaryFile(mode="w", suffix=".csv", newline="", encoding="utf-8", delete=False)
        writer = csv.DictWriter(temp, fieldnames=["time", "open", "high", "low", "close", "spread"])
        writer.writeheader()
        writer.writerows(rows)
        temp.close()
        self.addCleanup(lambda: Path(temp.name).unlink(missing_ok=True))
        return temp.name

    def row(self, stamp, spread=1):
        return {"time": stamp, "open": 10, "high": 11, "low": 9, "close": 10, "spread": spread}

    def test_clean_regular_series(self):
        path = self.write_csv([self.row(f"2026-01-01T00:0{i}:00+00:00", i) for i in range(3)])
        report = audit_csv(path, 1)
        self.assertEqual(report["status"], "ok")
        self.assertEqual(report["rows"], 3)
        self.assertEqual(report["gaps_over_expected_interval"], 0)
        self.assertEqual(report["spread_max"], 2)

    def test_gap_is_reported(self):
        path = self.write_csv([self.row("2026-01-01T00:00:00+00:00"), self.row("2026-01-01T00:10:00+00:00", 2)])
        report = audit_csv(path, 5)
        self.assertEqual(report["gaps_over_expected_interval"], 1)
        self.assertEqual(report["estimated_missing_minutes"], 5)

    def test_rejects_inconsistent_ohlc(self):
        path = self.write_csv([{"time": "2026-01-01T00:00:00+00:00", "open": 10, "high": 9, "low": 8, "close": 10, "spread": 1}])
        with self.assertRaisesRegex(ValueError, "Inconsistent OHLC"):
            audit_csv(path)

    def test_rejects_bad_interval(self):
        with self.assertRaises(ValueError):
            audit_csv("unused.csv", 0)

    def test_rejects_mixed_timezone_awareness(self):
        path = self.write_csv([self.row("2026-01-01T00:00:00+00:00"), self.row("2026-01-01T00:05:00")])
        with self.assertRaisesRegex(ValueError, "consistently include or omit timezone"):
            audit_csv(path, 5)

    def test_duplicate_and_out_of_order_timestamps_are_counted(self):
        path = self.write_csv([
            self.row("2026-01-01T00:00:00+00:00"),
            self.row("2026-01-01T00:00:00+00:00"),
            self.row("2025-12-31T23:55:00+00:00"),
        ])
        report = audit_csv(path, 5)
        self.assertEqual(report["duplicate_adjacent_timestamps"], 1)
        self.assertEqual(report["out_of_order_adjacent_timestamps"], 1)
        self.assertEqual(report["status"], "warning")

    def test_rejects_negative_spread(self):
        path = self.write_csv([self.row("2026-01-01T00:00:00+00:00", -0.5)])
        with self.assertRaisesRegex(ValueError, "Invalid spread"):
            audit_csv(path)

    def test_cli_writes_valid_json_with_trailing_newline(self):
        path = self.write_csv([self.row("2026-01-01T00:00:00+00:00")])
        output = Path(path).with_suffix(".json")
        result = subprocess.run(
            [sys.executable, "tools/arvan_data_audit.py", path, "--output", str(output)],
            capture_output=True,
            text=True,
            check=True,
        )
        self.assertIn('"rows": 1', result.stdout)
        self.assertTrue(output.read_text(encoding="utf-8").endswith("\\n"))
        self.assertEqual(json.loads(output.read_text(encoding="utf-8"))["rows"], 1)
        self.addCleanup(lambda: output.unlink(missing_ok=True))

    def test_even_count_spread_median_is_arithmetic_midpoint(self):
        path = self.write_csv([
            self.row("2026-01-01T00:00:00+00:00", 1),
            self.row("2026-01-01T00:05:00+00:00", 2),
        ])
        report = audit_csv(path, 5)
        self.assertEqual(report["spread_median"], 1.5)


if __name__ == "__main__":
    unittest.main()
