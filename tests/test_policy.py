"""Policy state, refused inputs, plan binding, fresh-session replay and terminal recovery."""
import json
from pathlib import Path
import subprocess
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
if __name__=='__main__':sys.path.insert(0,str(ROOT))
from rockyscience.policy import Policy

RED='arm {"band":"red"}'
BLUE='arm {"band":"blue"}'
DIM='record {"action":{"band":"red"},"reading":"dim"}'
BRIGHT='record {"action":{"band":"blue"},"reading":"bright"}'


class PolicyTests(unittest.TestCase):
    def setUp(self):
        self.run_cmd=Policy().command
        self.run_cmd('example')

    def unchanged(self,*lines):
        before=self.run_cmd('status')
        for line in lines:
            with self.subTest(line=line[:64]),self.assertRaises(ValueError):self.run_cmd(line)
            self.assertEqual(before,self.run_cmd('status'))

    def complete(self):
        for line in (RED,DIM,BLUE,BRIGHT):self.run_cmd(line)
        return self.run_cmd('export')

    def test_action_and_reading_refusal(self):
        self.unchanged(BLUE,DIM,'export','replay','example','load {}')
        self.run_cmd(RED)
        self.unchanged(RED,BLUE,BRIGHT,DIM.replace('dim','unknown'),
                       DIM.replace('"dim"','true'),DIM.replace('"dim"','"dim","x":1'))
        self.assertEqual(json.loads(self.run_cmd(DIM))['next'],{'band':'blue'})
        self.unchanged(RED,BRIGHT,'export','load {}')
        self.run_cmd(BLUE)
        self.unchanged(DIM,BRIGHT.replace('bright','unknown'))
        done=json.loads(self.run_cmd(BRIGHT))
        self.assertEqual(done['records'],2)
        self.assertEqual(done['stop'],'repeat in blue')
        self.unchanged(RED,BLUE,BRIGHT)

    def test_receipt_replay_in_another_session(self):
        receipt=self.complete()
        done=json.loads(self.run_cmd('replay'))
        other=Policy().command
        baseline=other('example')
        self.assertTrue(done['replayed'])
        self.assertEqual(json.loads(other('replay '+receipt)),done)
        self.assertEqual(other('status'),baseline)
        self.assertEqual(json.loads(receipt)['log_sha256'],done['log_sha256'])
        self.assertNotEqual(done['log_sha256'],json.loads(baseline)['log_sha256'])

    def test_replay_rejects_changed_evidence(self):
        receipt=self.complete()
        self.unchanged('replay '+receipt.replace('bright','dim'),
                       'replay '+receipt.replace('blue','red'),
                       'replay '+receipt.replace('log_sha256":"','log_sha256":"0'),
                       'replay '+receipt.replace('plan_sha256":"','plan_sha256":"0'))
        row=json.loads(receipt)
        row['events'].pop()
        self.unchanged('replay '+json.dumps(row))
        self.run_cmd('clear')
        self.run_cmd('load {"action":{"band":"red"},"on":{"dim":{"stop":"end"}}}')
        self.unchanged('replay '+receipt)

    def test_conditions_and_action_types(self):
        self.run_cmd('clear')
        a='{"k":1,"w":2}'
        b='{"k":1,"w":3}'
        node={'action':json.loads(a),'on':{'0':{'action':json.loads(a),'on':{'0':{'stop':'done'}}}}}
        start=json.loads(self.run_cmd('load '+json.dumps(node)))
        self.unchanged('arm '+b,'arm {"w":2,"k":true}','arm {"k":1.0,"w":2}')
        one=json.loads(self.run_cmd('arm {"w":2,"k":1}'))
        self.run_cmd('record {"action":'+a+',"reading":"0"}')
        two=json.loads(self.run_cmd('arm '+a))
        self.assertEqual(start['plan_sha256'],two['plan_sha256'])
        self.assertNotEqual(one['armed_sha256'],two['armed_sha256'])

    def test_malformed_tree_and_limits(self):
        self.run_cmd('clear')
        deep={'stop':'end'}
        for _ in range(33):deep={'action':{'mode':'x'},'on':{'ok':deep}}
        for raw in ('{}','{"stop":"x"}','{"action":{},"on":{}}',
                    '{"action":{"x":1},"on":{"ok":{"stop":""}}}',
                    '{"action":{"x":1,"x":2},"on":{"ok":{"stop":"end"}}}',
                    '{"action":{"x":NaN},"on":{"ok":{"stop":"end"}}}',
                    '{"action":{"x":"'+('a'*17000)+'"},"on":{"ok":{"stop":"end"}}}',
                    json.dumps(deep),'x'*50000):
            with self.subTest(raw=raw[:60]),self.assertRaises(ValueError):
                self.run_cmd('load '+raw)
        self.run_cmd('example')
        self.assertEqual(json.loads(self.run_cmd('status'))['records'],0)

    def test_terminal_command_guide_and_recovery(self):
        guide=(ROOT/'POLICY.md').read_text()
        lines=[s for s in guide.splitlines() if s.startswith('policy ')]
        self.assertEqual(len(lines),13)
        for invalid in (False,True):
            seq=lines[:]
            if invalid:
                seq.insert(4,'policy '+RED)
                seq.insert(6,'policy '+BRIGHT.replace('bright','unknown'))
            p=subprocess.run([sys.executable,'-SB','-m','rockyscience','tui'],cwd=ROOT,
                input='\n'.join(seq+['quit','']),text=True,capture_output=True,timeout=30)
            self.assertEqual(p.returncode,int(invalid),p.stderr+p.stdout)
            self.assertEqual(p.stdout.count('Error:'),2 if invalid else 0)
            self.assertEqual(p.stdout.count('"replayed":true'),2)
            self.assertIn('"stop":"repeat in blue"',p.stdout)
            self.assertIn('"stop":"retain range"',p.stdout)


if __name__=='__main__':unittest.main()
