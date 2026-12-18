"""Cross-check reports with the independent terminal tables, plus input and session tests."""
from copy import deepcopy
import csv
from fractions import Fraction
import json
from pathlib import Path
import subprocess
import sys
import unittest

from rockyscience.planner import interactive, plan

ROOT = Path(__file__).resolve().parents[1]
SIMPLE = dict(weights=[1, 1, 1, 1], readings=[[0,0,0],[0,1,0],[1,0,0],[1,0,1]],
              loss=[[0,2,1,2],[2,0,2,2],[1,2,0,2],[2,2,2,0]], blocks=[1,1])


class PlannerTest(unittest.TestCase):
    def test_all_schedules_against_marginal_model(self):
        with (ROOT/'experiments/source_timing/results.csv').open() as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len({(r['network'], r['schedule']) for r in rows}), 32)
        for row in rows:
            r = interactive(row['network'] + ' ' + row['schedule'])
            self.assertEqual(Fraction(r['numerator'], r['denominator']), Fraction(row['risk_fraction']))
            self.assertEqual(r['next'], min(json.loads(row['first_batch_sets'])))

    def test_next_purchase_changes(self):
        self.assertEqual(interactive('N2 2+1+1')['next'], [0,4])
        self.assertEqual(interactive('N2 2+1+1 10')['next'], [1])
        self.assertEqual(interactive('N2 2+1+1 10 0')['next'], [3])
        self.assertEqual(interactive('N2 2+1+1 10 1')['next'], [5])
        self.assertEqual(interactive('N2 2+1+1 10 0 1')['decision'], 2)

    def test_recover_entire_policy(self):
        for i, a in enumerate((0,0,1,1)):
            s = dict(SIMPLE, observed=[[a], [i % 2]])
            before = deepcopy(s)
            result = plan(s)
            self.assertEqual(result['next'], [])
            self.assertEqual(result['decision'], i)
            self.assertEqual(result['taken'], [[0], [a+1]])
            self.assertEqual(s, before)

    def test_posterior_weight_and_ties(self):
        s = dict(readings=[[0],[0],[1]], loss=[[0,9],[3,0],[4,6]], weights=[1,3,5],
                 blocks=[1], observed=[[0]])
        r = plan(s)
        self.assertEqual((r['numerator'], r['denominator'], r['decision']), (9,4,0))

    def test_schema(self):
        for field, cases in {
            'weights': [[], [1]*257, [1]*3, [0]*4, [True]*4, [10**9+1]*4, ['a']*4],
            'loss': [[[1]*9]*4, [[-1]]*4, [[0],[1],[0],[0,1]], [None]*4, [[1.0]]*4],
            'readings': [[[1]*9]*4, [[]]*4, [[-10**9-1]]*4, [[True]]*4],
            'blocks': [[1,1,1,1],[0],[True],[1,2,1],[2.0],[],None],
            'observed': [[[0,1]], [[True]], [[0],[0],[0]], [[11]], [0,0], [[None]]],
            'bogus': [None],
        }.items():
            for item in cases:
                with self.subTest(field=field, case=item), self.assertRaises(ValueError):
                    plan(dict(SIMPLE, **{field:item}))

    def test_bad_commands(self):
        for arg in ('', 'N6 1', 'N1 1++1', 'N2 4 10', 'N0 3+2', 'I 1 x', 'I 4 1000 0',
                    '{"blocks":[1],"blocks":[1]}', '{"loss":NaN}', 'file:input.json'):
            with self.subTest(arg=arg), self.assertRaises(ValueError):
                interactive(arg)

    def test_terminal_keeps_session(self):
        lines = ['lab source', 'status', 'plan N2 2+1+1 1', 'plan '+json.dumps(SIMPLE),
                 'plan N2 2+1+1 10 1', 'status', 'quit']
        p = subprocess.run([sys.executable, '-SB', '-m', 'rockyscience', 'tui'],
                           input='\n'.join(lines)+'\n', text=True, cwd=ROOT,
                           capture_output=True, timeout=15)
        self.assertEqual(p.stdout.count('| Error:'), 1, p.stdout)
        items = [json.loads(s[2:]) for s in p.stdout.splitlines() if s.startswith('| {')]
        self.assertEqual([x['next'] for x in items if 'next' in x], [[0], [5]])
        lines = p.stdout.splitlines()
        starts = [i for i, value in enumerate(lines) if value == '| budget  3']
        self.assertEqual(len(starts), 3, p.stdout)
        status = lines[starts[-1]:]
        self.assertIn('| readings  []', status)
        self.assertEqual(lines[starts[1]:starts[1]+len(status)], status)

if __name__ == '__main__':
    unittest.main()
