#!/usr/bin/env python3
"""Plant one wrong value at a time in a copy: build.py must stop and leave the page as it was. usage: python3 test_build.py
Written with AI assistance (Claude Opus 5.6, Anthropic)."""
import csv
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = pathlib.Path(__file__).resolve().parent
PLANTED = (
    ("AAPL", {"tsr": "999"}, "AAPL: ahead_by is not tsr less peer"),
    ("AAPL", {"fiscal_years": "6"}, "AAPL: 6 years from"),
    ("MSFT", {"accession": "0000000000-26-000000"}, "MSFT: the address does not belong"),
    ("MSFT", {"cik": "0000320193"}, "MSFT: two lines for one company"),
    ("TSLA", {"filed": "2025-12-30"}, "TSLA: filed before the year ended"),
    ("TSLA", {"tsr": "999", "peer": "1", "ahead_by": "998"}, "index.html does not say: Among all"),
    ("TSLA", {"cap_all_years_usd": "1000"}, "beat their own peer index"),
    ("TSLA", {"tsr": "999", "peer": "1", "ahead_by": "998"}, "with the highest granted pay"),
)


class Build(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.copy = pathlib.Path(folder.name)
        for name in ("build.py", "index.html", "companies.csv"):
            shutil.copy(HERE / name, self.copy)

    def build(self):
        return subprocess.run([sys.executable, "-B", str(self.copy / "build.py")], capture_output=True, text=True)

    def test_files_as_they_are(self):
        result = self.build()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual((self.copy / "index.html").read_bytes(), (HERE / "index.html").read_bytes())

    def test_wrong_values(self):
        page = (HERE / "index.html").read_bytes()
        for ticker, change, words in PLANTED:
            with self.subTest(ticker=ticker, change=change):
                with open(HERE / "companies.csv", encoding="utf-8", newline="") as f:
                    lines = list(csv.DictReader(f))
                line = next(r for r in lines if r["tickers"] == ticker)
                self.assertNotEqual(line, {**line, **change})
                line.update(change)
                with open(self.copy / "companies.csv", "w", encoding="utf-8", newline="") as f:
                    writer = csv.DictWriter(f, list(lines[0]), lineterminator="\n")
                    writer.writeheader()
                    writer.writerows(lines)
                result = self.build()
                self.assertNotEqual(result.returncode, 0, result.stdout)
                self.assertIn(words, result.stderr)
                self.assertEqual((self.copy / "index.html").read_bytes(), page)


if __name__ == "__main__":
    unittest.main()
