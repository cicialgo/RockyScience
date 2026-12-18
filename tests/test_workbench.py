"""Verify the RockyBench-80 Table 2 benchmark archive and public task release offline."""
import json
from pathlib import Path
import runpy
import subprocess
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
BENCHMARKS = ROOT / "benchmarks"
PUBLIC = BENCHMARKS / "rockybench80_public"


class RockyBench80Tests(unittest.TestCase):
    def test_recompute_table2_comparison(self):
        result = subprocess.run(
            [sys.executable, "-ISB", str(BENCHMARKS / "reproduce.py"), "--tables-only"],
            check=True,
            capture_output=True,
            text=True,
        )
        self.assertIn("flash RockyScience         [19, 20, 19, 20]      80    2    2005       4,625,337   78/80 ( 97.5%)", result.stdout)
        self.assertIn("sol   RockyScience         [18, 19, 20, 20]      80    3    1180         351,234   77/80 ( 96.3%)", result.stdout)
        self.assertIn("Holm12=0.0007925", result.stdout)
        self.assertIn("Holm12=0.01831", result.stdout)

    def test_rb80_pin_rejects_tampered_digest(self):
        mod = runpy.run_path(str(BENCHMARKS / "reproduce.py"))
        verify = mod["verify_and_print_rockybench80"]
        raw = (BENCHMARKS / "rockybench80.json").read_bytes()
        with patch.object(Path, "read_bytes", return_value=raw + b" "):
            with self.assertRaisesRegex(ValueError, "RockyBench-80 aggregate input"):
                verify(BENCHMARKS)

    def test_public_catalog_budgets_and_disciplines(self):
        catalog = json.loads((PUBLIC / "tasks.json").read_bytes())
        tasks = catalog["tasks"]
        self.assertEqual(len(tasks), 80)
        for prefix, discipline in (("RB-M", "math"), ("RB-P", "physics"), ("RB-C", "chemistry"), ("RB-S", "social")):
            subset = [t for t in tasks if t["task_id"].startswith(prefix)]
            self.assertEqual(len(subset), 20)
            self.assertTrue(all(t["discipline"] == discipline for t in subset))
        self.assertEqual(sum(t["budget"] for t in tasks), 350)
        self.assertEqual(sum(1 for t in tasks if t["budget"] > 0), 64)
        self.assertEqual(sum(1 for t in tasks if t["budget"] == 0), 16)

    def test_per_task_records_match_public_task_ids_and_aggregates(self):
        catalog = json.loads((PUBLIC / "tasks.json").read_bytes())
        rb = json.loads((BENCHMARKS / "rockybench80.json").read_bytes())
        public_ids = {t["task_id"] for t in catalog["tasks"]}
        self.assertEqual(set(rb["per_task"]), public_ids)
        for model in ("flash", "sol"):
            for arm in ("O", "X", "V", "S"):
                agg = rb["aggregates"][model][arm]
                strong = sum(rb["per_task"][tid][model][arm][1] for tid in public_ids)
                public = sum(rb["per_task"][tid][model][arm][0] for tid in public_ids)
                self.assertEqual((public, strong), (agg["public"], agg["strong"]))


if __name__ == "__main__":
    unittest.main()
