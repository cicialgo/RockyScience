"""Exercise the post-trial PQ05 completion counts and the original preview."""
from collections import Counter
import json
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
if __name__ == "__main__":
    sys.path.insert(0, str(ROOT))
from rockyscience.observability import interactive


def _request(pairs, key="prefix"):
    settings = [dict(q=q, band=b) for q, b in pairs]
    return "PQ05 " + json.dumps({key: settings})


def _counts(pairs):
    return json.loads(interactive(_request(pairs)).splitlines()[-1])


class PrefixLab(unittest.TestCase):
    def test_initial_and_all_first_scans(self):
        start = _counts([])
        self.assertEqual(start["safe_by_prefix"], [15])
        self.assertEqual(start["possible_completions"], 177100)
        profile = Counter()
        for q in range(5):
            for b in range(5):
                result = _counts([(q, b)])
                self.assertEqual(result["possible_completions"], 42504)
                profile[result["safe_completions"]] += 1
        self.assertEqual(profile, {0: 11, 2: 4, 3: 2, 4: 2, 5: 2, 14: 2, 15: 2})

    def test_same_preview_different_completions(self):
        a, b = [(2, 4)], [(3, 4)]
        start = [(1, 1), (2, 1)]
        self.assertEqual(_counts(a), _counts(b))
        self.assertEqual(_counts(a)["safe_completions"], 5)
        self.assertEqual(_counts(a)["distinct_signatures"], 8)
        x, y = _counts(start + a), _counts(start + b)
        for result in (x, y):
            self.assertEqual(result["distinct_signatures"], 31)
            self.assertEqual(result["minimum_hamming_distance"], 0)
            self.assertEqual(result["possible_completions"], 1540)
        self.assertEqual(x["safe_by_prefix"], [15, 3, 3, 2])
        self.assertEqual(y["safe_by_prefix"], [15, 3, 3, 0])

    def test_full_set_and_reordered_prefix(self):
        choices = [(0, b) for b in range(5)] + [(1, 0)]
        result = _counts(choices)
        self.assertEqual(result["possible_completions"], 1)
        self.assertEqual(result["safe_by_prefix"], [15, 0, 0, 0, 0, 0, 0])
        trial = [(1, 1), (2, 1), (2, 4)]
        self.assertEqual(_counts(trial[::-1])["safe_completions"], 2)
        self.assertEqual(_counts(trial)["safe_completions"], 2)

    def test_preview_stays_separate(self):
        self.assertIn("prefix", interactive(""))
        self.assertIn("Post-trial", interactive("PQ05 help"))
        self.assertNotIn("prefix", interactive("PI05 help"))
        pairs = [(1, 1), (2, 1), (2, 4)]
        original = json.loads(interactive(_request(pairs, "queries")).splitlines()[-1])
        self.assertEqual(original, {"distinct_signatures": 31, "minimum_hamming_distance": 0})
        self.assertEqual(set(_counts(pairs)), set(original) | {
            "safe_by_prefix", "safe_completions", "possible_completions"})

    def test_invalid_prefixes(self):
        bad = [
            'PI05 {"prefix":[]}', 'PQ05 {"prefix":null}', 'PQ05 {"prefix":{}}',
            'PQ05 {"prefix":[],"queries":[]}', 'PQ05 {"prefix":[],"forward":[]}',
            'PQ05 {"prefix":[],"prefix":[]}', 'PQ05 {"prefix":[{"q":1,"band":1,"id":0}]}',
            'PQ05 {"prefix":[{"q":1}]}', 'PQ05 {"prefix":[{"q":1,"band":NaN}]}',
            'PQ05 {"prefix":[{"q":1,"q":2,"band":0}]}', 'PQ05 {"prefix":[[1,2]]}',
            _request([(0, 1), (0, 1)]), _request([(0, i) for i in range(5)] + [(1, 0), (1, 1)]),
            _request([(True, 0)]), _request([(1, False)]), _request([(1.0, 0)]),
            _request([(-1, 0)]), _request([(5, 2)]), _request([(3, 5)]),
        ]
        for req in bad:
            with self.subTest(req=req), self.assertRaises(ValueError):
                interactive(req)
        self.assertEqual(_counts([])["safe_completions"], 15)

    def test_guide_in_terminal(self):
        lines = (ROOT / "PREFIX.md").read_text(encoding="utf-8").splitlines()
        commands = [line for line in lines if line.startswith("design ")]
        self.assertEqual(len(commands), 5)
        response = subprocess.run(
            [sys.executable, "-SB", "-m", "rockyscience", "tui"], cwd=ROOT,
            input="\n".join(commands + ["quit", ""]), capture_output=True,
            text=True, timeout=30)
        self.assertEqual(response.returncode, 0, response.stderr + response.stdout)
        self.assertEqual(response.stdout.count("post-trial diagnostic"), 5)
        rows = [json.loads(line[2:]) for line in response.stdout.splitlines()
                if line.startswith("| {") and '"safe_completions"' in line]
        self.assertEqual([item["safe_completions"] for item in rows], [15, 5, 5, 2, 0])


if __name__ == "__main__":
    unittest.main()
