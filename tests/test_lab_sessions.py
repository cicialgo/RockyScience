"""Exercise the public TUI, including error recovery and cross-domain switches."""
from contextlib import redirect_stdout
from hashlib import sha256
from io import StringIO
from types import SimpleNamespace
import json
import shutil
import unittest
from unittest.mock import patch

from rockyscience import terminal
from rockyscience.labs import LabSession
from rockyscience.packs.math_lean import lean_core


def commands(*lines):
    data = StringIO('\n'.join(lines)+'\n')
    out = StringIO()
    with patch('sys.stdin', data), redirect_stdout(out):
        result = terminal.run(SimpleNamespace(tasks=str(terminal.DEFAULT_TASKS)))
    return result, out.getvalue()


SOURCE = '{"reports":[5,0,5], "losses":[2.339968,2.523097,2.875391]}'
FORCE = '{"full_fz":0.53893298,"inner_fz":-0.45593959,"full_rms_noise":0.01548022,"inner_rms_noise":0.01051378}'


def source():
    lab = LabSession('source')
    for i in (2,4,7):
        lab.perform("acquire",'{"id":%d}'%i)
    return lab


class LabTests(unittest.TestCase):
    def test_receipt_and_replay_bind_exact_values_and_history(self):
        lab = source()
        first = lab.perform('submit',SOURCE)
        self.assertEqual(first['receipt']['sha256'],sha256(SOURCE.encode()).hexdigest())
        first['receipt']['sha256'] = 'irrelevant'
        self.assertTrue(lab.replay()['claim_rechecked'])
        for cmd in ("probe","acquire","submit","check"):
            with self.assertRaisesRegex(ValueError,'closed'):
                lab.perform(cmd,SOURCE)
        other = source()
        second = other.perform('submit',SOURCE.replace(' ',''))
        self.assertNotEqual(second['receipt']['trace_sha256'],lab.receipt()['receipt']['trace_sha256'])
        other.reads[0] = (other.reads[0][0], '{}')
        with self.assertRaisesRegex(ValueError,'differs'):
            other.replay()
        with self.assertRaisesRegex(ValueError,'integrity'):
            other.receipt()

    def test_open_replay_and_changed_claim_check(self):
        lab = source()
        self.assertFalse(lab.perform('replay','')['claim_rechecked'])
        with self.assertRaises(ValueError):
            lab.perform("submit", SOURCE.replace("2.339968","2.0"))
        with self.assertRaises(ValueError):
            lab.receipt()
        lab.perform("submit",SOURCE)
        with patch('rockyscience.source_lab.SourceLab.check',return_value={'pass':False}):
            with self.assertRaises(ValueError):
                lab.replay()

    def test_public_terminal_experiments(self):
        for name, example in (('source',SOURCE),('force',FORCE)):
            lines = LabSession(name).guide()
            code, text = commands('lab', *lines, 'status', 'check '+example,
                                  'submit '+example,'receipt','replay','quit')
            self.assertEqual(code,0,text)
            self.assertIn('Public lab check PASS',text)
            self.assertIn('"claim_rechecked":true',text)
            self.assertIn(sha256(example.encode()).hexdigest(), text)
            self.assertNotIn('strong_pass', text)

    @unittest.skipUnless(shutil.which("cc"), "C99 compiler required")
    def test_rig_guide_reaches_a_rechecked_claim(self):
        code, guide = commands('lab rig', 'guide')
        self.assertEqual(code, 0, guide)
        lines = guide.splitlines()
        # Copy the displayed example as a reader would, without stripping prefixes.
        code, text = commands(*lines[lines.index('lab rig'):], 'quit')
        self.assertEqual(code, 0, text)
        self.assertIn('Public lab check PASS', text)
        result = json.loads(text.splitlines()[-1].removeprefix('| '))
        self.assertEqual(result['measurements_reproduced'], 2)
        self.assertTrue(result['claim_rechecked'])

    def test_malformed_requests_continue_and_switching_clears_state(self):
        code, text = commands('lab rig','acquire {"action":3,"action":4}',
                              'acquire '+('{"action":'+'['*2000+'0'+']'*2000+'}'),
                              'acquire {"action":3}','replay','lab source','replay',
                              'open RB-P02','acquire {"action":4}','replay','list')
        self.assertEqual(code,1)
        self.assertIn('"measurements_reproduced":1',text)
        self.assertIn('"measurements_reproduced":0',text)
        self.assertIn('80 verified tasks',text)
        self.assertEqual(text.count('| Error:'),4)

    def test_lean_missing_cannot_commit(self):
        with patch.object(lean_core, "_run",side_effect=OSError("missing")):
            code,text = commands('lab proof','guide','probe {"search":"Nat.add_right_comm"}',
                                 'submit {"lemma":"simp","claim":"simp"}','receipt','status')
        self.assertEqual(code,1)
        self.assertIn('unavailable',text)
        self.assertIn('signatures',text)
        self.assertIn('No accepted lab claim',text)
        self.assertNotIn('claim verified and closed',text)

    def test_all_examples_are_progressive(self):
        code,text = commands('lab rig','guide','lab force','guide','lab proof','guide',
                             'lab source','guide','replay')
        self.assertEqual(code,0,text)
        self.assertNotIn('"pass":true',text)
        self.assertIn('"measurements_reproduced":0',text)
        self.assertNotIn('trace_sha256',text)


if __name__=='__main__':
    unittest.main()
