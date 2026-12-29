import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from summarize import read_logs


class ReadLogsTest(unittest.TestCase):
    def test_reads_rows_by_column_name(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "logs.csv"
            path.write_text("service,severity\neta-routing,ERROR\n", encoding="utf-8")
            self.assertEqual(
                read_logs(path), [{"service": "eta-routing", "severity": "ERROR"}]
            )


if __name__ == "__main__":
    unittest.main()
