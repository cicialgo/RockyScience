import itertools
import json
import subprocess
import sys
import unittest
from pathlib import Path
from rockyscience.observability import interactive
from rockyscience.observability.radio_demo import demo


class InstrumentDesignTest(unittest.TestCase):
    def test_examples(self):
        for label, field, expected in (("PA03", "rank", 6), ("PL03", "nominal_rank", 9),
                                        ("PC03", "log_rank", 7), ("PI03", "nominal_rank", 18)):
            with self.subTest(label=label):
                command, _, data = interactive(label).splitlines()
                self.assertEqual(json.loads(data)[field], expected)
                self.assertEqual(interactive(command[len("design "):]).splitlines()[-1], data)
                self.assertIn("preview", interactive(label + " help"))
                self.assertIn(label, interactive(""))

    def test_strict_arguments(self):
        for spec in ('PC03 {"queries":[{"frame":135}]}', 'PC03 {"queries":[{"frame":true}]}',
                     'PL03 {"queries":[{"port":0,"bus":4,"field":0}]}',
                     'PI03 {"queries":[{"turn":0,"field":"other","band":0,"mode":"P"}]}',
                     'PA03 {"queries":[{"scan":2},{"scan":2}]}', 'PA03 {"queries":[{"scan":32}]}',
                     'PA03 {"queries":[{"scan":1,"scan":0}]}', 'PA03 {"queries":[1,2,3,4,5,6,7]}',
                     'PC03 {"queries":[],"state":1}', 'PC03 {"queries":null}', 'radio {"bands":[1,1]}',
                     'radio {"bands":[-2,3]}', 'radio {"bands":[true,0]}', 'radio {"source":1}',
                     'PA03 ' + 'x' * 16385, '../x {}', 'PL03 {"queries":[NaN]}'):
            with self.subTest(spec=spec[:80]), self.assertRaises(ValueError):
                interactive(spec)

    def test_all_radio_band_orders(self):
        for n in (2, 3):
            for bands in itertools.permutations(range(-2, 3), n):
                result = demo(list(bands))
                self.assertEqual(set(result["resolving_bands"]), {i for i in bands if abs(i) < 2})
                self.assertEqual([r["band"] for r in result["readings"]], list(bands))

    def test_plan_only(self):
        self.assertEqual(interactive("PA03"), interactive("PA03"))
        self.assertIn('0.307771', interactive('radio {"bands":[-2,0,2]}'))
        self.assertEqual(json.loads(interactive('PC03 {"queries":[]}').splitlines()[-1])["free_slots"], 10)

    def test_terminal(self):
        script = 'design\ndesign radio\ndesign PA03\ndesign PL03\ndesign PC03\ndesign PI03\nquit\n'
        command = [sys.executable, "-SB", "-m", "rockyscience", "tui"]
        result = subprocess.run(command, input=script, cwd=Path(__file__).resolve().parents[1],
                                capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
        self.assertIn("resolving_bands", result.stdout)
        self.assertEqual(result.stdout.count("simulated design only"), 4)
