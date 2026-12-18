"""Incremental Web evidence, replay and stopping certificate."""
from contextlib import redirect_stdout
from io import StringIO
from itertools import combinations
import unittest
from unittest.mock import patch

from rockyscience import reader
from rockyscience.terminal import _Session
from rockyscience.packs.social_evidence.instrument import multi_slot_early_stop


class TestReading(unittest.TestCase):
    def test_replay_uses_only_opened_passages(self):
        with patch.object(reader, 'read_file', wraps=reader.read_file) as log, redirect_stdout(StringIO()) as out:
            ui = _Session({})
            ui.command('paper', '4')
            for pid in ('A1', 'A3', 'B1', 'B2', 'B2'):
                ui.command('read', pid)
            ui.command('replay', '')
            with self.assertRaises(ValueError):
                ui.command('read', 'B3')
        self.assertEqual([c.args[0].stem for c in log.call_args_list], ['catalog', 'A1', 'A3', 'B1', 'B2'] * 2)
        self.assertIn('ABSTAIN', out.getvalue())
        self.assertIn('Reading history verified', out.getvalue())

    def test_changed_policy_or_receipt_cannot_replay(self):
        s = reader.Session()
        for pid in reader.TOUR:
            s.open(pid)
        r = s.receipt()
        self.assertEqual(r['citation'], ('A1', 'A2'))
        with self.assertRaises(ValueError):
            reader.Session(margin=4).verify(reader.encode(r))
        r['opened'].reverse()
        with self.assertRaises(ValueError):
            reader.Session().verify(reader.encode(r))

    def test_switch_clears_previous_session(self):
        ui = _Session({})
        with redirect_stdout(StringIO()):
            ui.command('paper', '2')
            ui.command('demo', 'phys')
        with self.assertRaises(ValueError):
            ui.command('replay', '')

    def test_all_visibility_patterns(self):
        s = reader.Session()
        for pid in reader.TOUR:
            s.open(pid)
        stopped = 0
        for margin in (0, 1, 2, 3, 4, 8):
            def at(shown):
                return reader.decide(s.papers, [{p: s.opened[p]["scores"][i] for p in shown}
                                                 for i in (0, 1)], margin)
            full = at(tuple(s.opened))
            for k in range(7):
                for subset in combinations(s.opened, k):
                    r = at(subset)
                    bound = multi_slot_early_stop([dict(paper_id=p, unread_passages=r['unread'][p],
                        visible_winners=r['capacity'][p]-r['unread'][p]) for p in s.refs], 2)
                    self.assertEqual(bound['early_abstain_certified'], r['stop'])
                    if r["stop"]:
                        stopped += 1
                        self.assertEqual(full['status'], 'abstain')
        self.assertGreater(stopped, 0)

    def test_tied_and_duplicate_visible_winners(self):
        papers = dict(A1='A', A2='A', B1='B')
        d = reader.decide(papers, [dict(A1=5, A2=1)]*2, 2)
        self.assertEqual(d['capacity']['A'], 1)
        self.assertTrue(d['stop'])
        d = reader.decide(papers, [dict(A1=5, A2=5)]*2, 0)
        self.assertEqual(d['winners'], (None, None))
