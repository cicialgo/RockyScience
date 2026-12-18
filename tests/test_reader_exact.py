"""Synthetic fixed-score comparisons and early-abstention checks."""
from itertools import combinations, product
import unittest

from rockyscience.reader import decide


PAPERS = {"A1": "A", "A2": "A", "B1": "B", "B2": "B"}
N = 2**54


class TestReaderExact(unittest.TestCase):
    def test_mixed_gap_preserves_a_later_joint_citation(self):
        rows = [{"A1": N + 2, "A2": 0, "B1": float(N)},
                {"A1": 0, "A2": 10, "B1": 1}]
        visible = decide(PAPERS, rows, cutoff=1)
        self.assertEqual(visible["gaps"], (2, 9))
        self.assertEqual(visible["winners"], ("A1", "A2"))
        self.assertEqual(visible["capacity"], {"A": 2, "B": 1})
        self.assertFalse(visible["stop"])
        self.assertEqual(visible["status"], "read")
        rows[0]["B2"], rows[1]["B2"] = N + 1, 0
        full = decide(PAPERS, rows, cutoff=1)
        self.assertEqual(full["gaps"], (1, 9))
        self.assertEqual(full["status"], "cite")
        self.assertEqual(full["citation"], ("A1", "A2"))

    def test_gap_just_below_threshold_rounds_up_for_display_only(self):
        papers = {"A1": "A", "B1": "B"}
        for rival, expected in ((2**-55, None), (0.0, "A1"), (-2**-55, "A1")):
            with self.subTest(rival=rival):
                self.assertEqual(1 - rival, 1.0)
                result = decide(papers, [{"A1": 1, "B1": rival}], cutoff=1)
                self.assertEqual(result["peaks"], ("A1",))
                self.assertEqual(result["winners"], (expected,))
                self.assertEqual(result["status"], "cite" if expected else "abstain")

    def test_negative_scores_and_true_ties_at_zero_margin(self):
        rows = [{"A1": -float(N), "A2": -N - 1},
                {"A1": -N, "A2": -float(N)},
                {"A1": -0.0, "A2": 0}]
        result = decide(PAPERS, rows, cutoff=0)
        self.assertEqual(result["winners"], ("A1", None, None))
        self.assertEqual(result["gaps"], (1, 0, 0))

    def test_duplicate_winner_keeps_only_strictly_stronger_slot(self):
        wide = {"A1": 1, "A2": 0.0}
        narrow = {"A1": 1, "A2": 2**-55}
        for rows, expected in (([wide, narrow], ("A1", None)),
                               ([narrow, wide], (None, "A1")),
                               ([narrow, narrow], (None, None))):
            with self.subTest(rows=rows):
                result = decide(PAPERS, rows, cutoff=0.5)
                self.assertEqual(result["winners"], ("A1", "A1"))
                self.assertEqual(result["slots"], expected)
                self.assertEqual(result["capacity"]["A"], 1)

    def test_all_binary_score_tables_and_visible_subsets(self):
        # Two questions, four passages. A unique high bit wins by exactly one.
        # Compute the full outcome directly from bit positions, independently
        # of the reader's ranking and capacity calculations.
        ids = tuple(PAPERS)
        subsets = [s for size in range(4) for s in combinations(ids, size)]
        stops = citations = 0
        for bits in product((0, 1), repeat=8):
            high = [[p for p, bit in zip(ids, row) if bit]
                    for row in (bits[:4], bits[4:])]
            joint = (all(len(h) == 1 for h in high) and high[0] != high[1]
                     and PAPERS[high[0][0]] == PAPERS[high[1][0]])
            for cutoff in (0, 1):
                def evaluate(shown):
                    rows = [{p: N + 1 if p in h else float(N) for p in shown} for h in high]
                    return decide(PAPERS, rows, cutoff)

                full = evaluate(ids)
                self.assertEqual(full["status"], "cite" if joint else "abstain", (bits, cutoff))
                citations += joint
                for subset in subsets:
                    visible = evaluate(subset)
                    if visible["stop"]:
                        stops += 1
                        self.assertEqual(full["status"], "abstain", (bits, cutoff, subset))
        self.assertEqual(citations, 8)
        self.assertGreater(stops, 0)
