"""Standard-library checks. Run with python3 -ISB test_reproduce.py."""
from fractions import Fraction
from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from pathlib import Path
import unittest


spec = spec_from_file_location('policy', Path(__file__).resolve().with_name('reproduce.py'))
policy = module_from_spec(spec)
spec.loader.exec_module(policy)


class PolicyTests(unittest.TestCase):
    def test_published_counts(self):
        rows, stops = policy.reproduce(policy.load())
        for field, expected in (
            ('displays', (810, 810)), ('eligible', (108, 108)),
            ('visible', (324,324)), ('visible_exact', (34,202)), ('with_empty', (151,359)), ('negative', (702, 702)),
            ('partial', (216, 216)), ('exact', (185, 561)), ('joint', (9, 66)),
            ('abstain', (696, 696)), ('uniform', (16, 66)), ('leader', (30, 132)),
        ):
            self.assertEqual(tuple(rows[m][field] for m in policy.READERS), expected, field)
        self.assertEqual([stops['at' + str(n)] for n in (4, 5, 6)], [156, 304, 350])
        self.assertEqual((stops['saved'], stops['budget'], stops['added']), (616, 1620, 1004))
        self.assertEqual(stops['uniform_added'], Fraction(2307, 2))
        self.assertEqual((stops['citations'], stops['abstentions'], stops['drift']), (198, 612, 0))
        self.assertEqual(f"{float(stops['saved'] / stops['budget']):.2%}", '38.02%')

    def test_order_and_ties(self):
        for a, b, order, p in ((0, 1, 1, 1), (0, 1, -1, 0), (1, 1, 0, 0), (0, 0, 0, 1),
                               (0, 1, 0, .5), (-1, -1, 0, .5), (-1, 0, -1, 1)):
            self.assertEqual(policy.left_probability(a, b, order), p)
        with self.assertRaises(ValueError):
            policy.left_probability(-1, 0, 1)

    def test_stop_against_injective_assignments(self):
        # Three passages per paper. Each query may use its eligible visible winner
        # or any unread passage. Duplicate identities may only be used once.
        for unread in ((), (2,), (5,), (2, 5)):
            visible = set(range(6)) - set(unread)
            for a, b in product(visible | {None}, repeat=2):
                eligible = {a, b} - {None}
                w = tuple(sum(d // 3 == side for d in eligible) for side in (0, 1))
                u = tuple(sum(d // 3 == side for d in unread) for side in (0, 1))
                possible = any(x != y and x // 3 == y // 3
                               for x in ({a} | set(unread)) - {None}
                               for y in ({b} | set(unread)) - {None})
                self.assertEqual(policy.stop(w, u), not possible)

    def test_each_opening_independently(self):
        # A branch the margin policy never visits must be safe under random ordering.
        for row in policy.load()['states']:
            if max(row[9:11]) == 2:
                self.assertEqual(policy.reads(row[3:5], row[5:7], 0), 6)
                self.assertEqual(policy.reads(row[3:5], row[7:9], 1), 6)
        self.assertEqual(policy.reads((0, 0), (1, 0), 0), 4)
        self.assertEqual(policy.reads((1, 0), (1, 0), 0), 5)
        self.assertEqual(policy.reads((1, 0), (1, 0), 1), 6)

    def test_reject_corruption(self):
        with self.assertRaisesRegex(ValueError, 'digest'):
            policy.load(Path(__file__))
        for rows in ([[1, 2], [1, 3]], [[1, -2]], [[1, False]]):
            with self.assertRaises(ValueError):
                list(policy.bins(rows, 2, 1))
        data = policy.load()
        data['states'][0][9:11] = [2, 2]
        with self.assertRaisesRegex(ValueError, 'multiplicity'):
            policy.reproduce(data)

    def test_replaying_policy_changes_effect_of_same_evidence(self):
        data = policy.load()
        rows, _ = policy.reproduce(data)
        # Reverse which leader has the larger gap on mixed-source extension rows.
        for r in data['OpenScholar']['extension']:
            if r[0] != r[1]:
                r[2] = -r[2]
        altered, _ = policy.reproduce(data)
        self.assertEqual(altered['OpenScholar']['uniform'], rows['OpenScholar']['uniform'])
        self.assertLess(altered['OpenScholar']['leader'], rows['OpenScholar']['leader'])


if __name__ == '__main__':
    unittest.main()
