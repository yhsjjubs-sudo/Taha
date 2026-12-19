import tempfile
import unittest
from pathlib import Path

from tools.arvan_csv_replay import load_candles


class CsvLoaderTests(unittest.TestCase):
    def write_csv(self, body):
        temp = tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", suffix=".csv", delete=False)
        temp.write(body)
        temp.close()
        self.addCleanup(Path(temp.name).unlink, missing_ok=True)
        return temp.name

    def test_loads_valid_csv(self):
        path = self.write_csv(
            "time,open,high,low,close\n"
            "t0,10,11,9,10.5\n"
            "t1,10.5,12,10,11.5\n"
            "t2,11.5,13,11,12.5\n"
        )
        rows = load_candles(path)
        self.assertEqual(len(rows), 3)
        self.assertEqual(rows[1]["close"], 11.5)

    def test_missing_columns_rejected(self):
        path = self.write_csv("time,open,close\nt0,1,1\nt1,1,2\nt2,2,3\n")
        with self.assertRaises(ValueError):
            load_candles(path)

    def test_non_numeric_price_rejected(self):
        path = self.write_csv(
            "time,open,high,low,close\n"
            "t0,1,2,0,1\n"
            "t1,one,2,0,1\n"
            "t2,1,2,0,1\n"
        )
        with self.assertRaises(ValueError):
            load_candles(path)

    def test_inverted_range_rejected(self):
        path = self.write_csv(
            "time,open,high,low,close\n"
            "t0,1,2,0,1\n"
            "t1,1,0,2,1\n"
            "t2,1,2,0,1\n"
        )
        with self.assertRaises(ValueError):
            load_candles(path)


if __name__ == "__main__":
    unittest.main()
