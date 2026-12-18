"""Regression tests for public XXZ feedback, decoding and command tables."""
import json
from pathlib import Path
import random
import runpy
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
if __name__ == "__main__":
    sys.path.insert(0, str(ROOT))

from rockyscience.observability import interactive
from rockyscience.observability.feedback import evaluate
from rockyscience.observability.manybody import _pq_code


def readings(settings, codes):
    return [dict(q=j//5, band=j%5, code=value) for j, value in zip(settings, codes)]


OPEN = (11, 12, 18, 19)
LEFT = readings(OPEN, (9, 11, 9, 13))
RIGHT = readings(OPEN, (10, 11, 9, 11))
MENU = [[16], [17]]


class Feedback(unittest.TestCase):
    def test_disjoint_choices(self):
        a, b = [evaluate(r, MENU) for r in (LEFT, RIGHT)]
        self.assertEqual((a["command_bit"], b["command_bit"]), (0, 1))
        self.assertTrue(set(a["safe_next"]).isdisjoint(b["safe_next"]))
        self.assertEqual(a["candidates"], [5, 14, 21])
        self.assertEqual(b["candidates"], [14, 15])
        self.assertEqual(a["compatible_without_error"], [])

    def test_decode_two_histories(self):
        for r, j, z in ((LEFT, 16, 11), (RIGHT, 17, 14)):
            result = evaluate(r + readings([j], [z]))
            self.assertEqual(result['status'], "identified")
            self.assertEqual(result["candidates"], [14])
            self.assertEqual(result['remaining_scans'], 0)

    def test_disagreement_is_not_impossible(self):
        ideal = [_pq_code(14, *divmod(j, 5)) for j in OPEN]
        r = readings(OPEN, ideal)
        self.assertEqual(evaluate(r)["compatible_without_error"], [14])
        self.assertEqual(evaluate(r)["status"], "identified")
        self.assertEqual(evaluate(r + readings([16], [31]))['candidates'], [14])

    def test_impossible(self):
        r = evaluate(readings(OPEN, (31, 31, 31, 31)), MENU)
        self.assertEqual([r["status"],r["candidates"],r["command_bit"]], ["inconsistent",[],None])

    def test_unresolved(self):
        for n in [2,3,4,5]:
            r = evaluate(readings(range(n), [2,0,0,0,0]))
            self.assertEqual(r["status"],"unresolved")
            self.assertFalse(r["safe_next"])

    def test_menu_can_fail_when_a_suffix_exists(self):
        r = evaluate(LEFT, [[17],[13]])
        self.assertEqual(r["status"],"continue")
        self.assertIsNone(r["command_bit"])
        self.assertEqual(r["selected_suffix"],[])
        self.assertTrue(r["safe_next"])

    def test_order_and_symmetry(self):
        self.assertEqual(evaluate(LEFT),evaluate(LEFT[::-1]))
        self.assertEqual(evaluate(LEFT,MENU[::-1])["command_bit"],1)
        flip = lambda j: ((-(j//5))%5)*5 + j%5
        other = evaluate([dict(q=-r["q"]%5,band=r["band"],code=r["code"]) for r in LEFT])
        self.assertEqual(set(other["safe_next"]), set(map(flip,evaluate(LEFT)["safe_next"])))
        self.assertEqual(set(other["candidates"]), {x^24 for x in (5,14,21)})

    def test_early_batches(self):
        for prefix, menu in [
                ([8], [[5,6,16,21],[6,7,13,19]]),
                ([6,8], [[5,7,11],[5,16,21]]),
                ([6,11,16], [[5,12],[14,17]])]:
            for x in range(4):
                start = readings(prefix, [_pq_code(x,*divmod(j,5)) for j in prefix])
                result = evaluate(start,menu)
                if len(prefix)==3 and x==1:
                    self.assertEqual(result["status"], "identified")
                    self.assertEqual(result["candidates"], [x])
                    self.assertIsNone(result["command_bit"])
                    continue
                self.assertEqual(result["status"],"continue")
                tail = result["example_suffix"]
                self.assertEqual(len(tail),5-len(prefix))
                end = start + readings(tail, [_pq_code(x,*divmod(j,5)) for j in tail])
                self.assertEqual(evaluate(end)["candidates"],[x])
                if len(prefix)==3:
                    self.assertIn(result['command_bit'],(0,1))

    def test_reject_bad_readings(self):
        for r in [True,None,[],{},[1],[{}],LEFT*2,LEFT[:1]*2,
                  *[[dict(LEFT[0], **{key:v})] for key,v in
                    [('q',True),('q',-1),('q',5),('band',1.0),('code',False),
                     ('band',5),('code',0.0),('code',32),('code',-1),('extra',0)]]]:
            with self.subTest(r=r),self.assertRaises(ValueError):
                evaluate(r)
        for text in ['{"feedback":[],"feedback":[]}', '{"feedback":[],"menu":null}',
                     '{"feedback":1,"forward":[]}', '{"feedback":NaN}']:
            with self.assertRaises(ValueError):
                interactive("PQ05 "+text)

    def test_reject_bad_tables(self):
        for menu in [0,[],[[],[]],[[1],[1]],[[1],[2],[3]],[[11],[16]],[[16],[25]],
                     [[True],[1]], [[0.],[2]],[[1,2],[3,4]]]:
            with self.subTest(menu=menu), self.assertRaises(ValueError):
                evaluate(LEFT,menu)
        for menu in [[[1,2],[2,1]],[[1,2],[3,3]]]:
            with self.assertRaises(ValueError):
                evaluate(LEFT[:3],menu)
        with self.assertRaises(ValueError):
            evaluate(LEFT+readings([17],[13]),MENU)

    def test_menu_counter_against_subsets(self):
        old_path = sys.path[:]
        old_modules = set(sys.modules)
        try:
            counter = runpy.run_path(str(ROOT/'experiments/campaign/manybody/commands.py'))['minimum']
            rng = random.Random(321)
            for n in range(1,9):
                for _ in range(40):
                    rows = [rng.randrange(1,1<<n) for _ in range(8)]
                    sets = [s for s in range(1,1<<n) if all(s & v for v in rows)]
                    sizes = [bin(s).count("1") for s in sets]
                    ans = counter(rows)
                    self.assertEqual(ans[:2], (min(sizes),sizes.count(min(sizes))))
        finally:
            sys.path[:] = old_path
            for key in ('timing','census','kernel'):
                if key not in old_modules:
                    sys.modules.pop(key,None)

    def test_actual_terminal(self):
        self.assertIn("!rockyscience/observability/feedback.py",
                      (ROOT/".dockerignore").read_text().splitlines())
        commands = [row for row in interactive("PQ05 feedback").splitlines() if row.startswith("design ")]
        self.assertEqual(len(commands),2)
        guide = [line for line in (ROOT/"FEEDBACK.md").read_text().splitlines()
                 if line.startswith("design PQ05 ")]
        self.assertEqual(guide[:2],commands)
        self.assertEqual(len(guide),4)
        output = subprocess.run([sys.executable, "-SB","-m","rockyscience","tui"], cwd=ROOT,
                                input="\n".join([*guide,"quit",""]),text=True,capture_output=True,
                                timeout=30,check=True).stdout
        events=[json.loads(row[2:]) for row in output.splitlines() if row.startswith('| {')]
        self.assertEqual([e["candidates"] for e in events[2:]],[[0],[0]])
        events=events[:2]
        self.assertEqual([e['command_bit'] for e in events], [0,1])
        self.assertEqual([e['selected_suffix'] for e in events], [[5,12],[14,17]])
        for command, e, codes in zip(commands, events, [[5,9],[11,12]]):
            history = json.loads(command.split(" ",2)[2])["feedback"]
            self.assertEqual(evaluate(history+readings(e["selected_suffix"],codes))["candidates"],[0])


if __name__ == "__main__":
    unittest.main()
