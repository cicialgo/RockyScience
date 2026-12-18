"""Check the counts, consistency at every prefix, and the actual TUI session boundary."""
import json
import unittest
from itertools import combinations, product
from rockyscience.diffractionlab.preview import preview
from rockyscience.labs import LabSession

def probe(prefix):
    return json.dumps({"op":"preview","exposures":prefix})

def positions(exposures):
    return [[j//3,j%3,0] for j in exposures]

class PrefixTest(unittest.TestCase):
    def test_totals(self):
        self.assertEqual(preview([])['possible_sets'],67945521)
        self.assertEqual(preview([])['generic_full_rank_sets'],941192)
        self.assertEqual(sum(preview(positions(g))['still_possible'] for g in combinations(range(9),6)),8)
        for g in combinations(range(9),5):
            p=positions(g)
            total=0
            seen=set(map(tuple,p))
            for x in product(range(3),range(3),range(-3,4)):
                if x not in seen:
                    total+=int(preview(p+[list(x)])['still_possible'])
            self.assertEqual(total,preview(p)['generic_full_rank_sets'])

    def test_preflight_is_free(self):
        sess=LabSession("diffraction")
        p=positions([0,2,6,8,4])
        f=sess.perform("probe",probe(p))
        self.assertEqual((f['generic_full_rank_sets'],f['possible_sets']),(28,58))
        self.assertFalse(sess.perform("probe",probe(p+[[1,1,2]]))['still_possible'])
        self.assertTrue(sess.perform("probe",probe(p+[[0,1,3]]))['still_possible'])
        self.assertEqual(sess.reads,[])
        sess.perform("acquire",'{"offset":1}')
        sess.perform("probe",probe([]))
        self.assertEqual(len(sess.reads),1)

    def test_bounds(self):
        bad=[None,True,"12",{},[[1,1]],[[1,1,0]]*2,[[2,2,4]],[[3,0,1]],[[False,1,1]],[[0,0,0.]],positions(range(7))]
        for z in bad:
            with self.assertRaises(ValueError):preview(z)

    def test_nonextendible(self):
        a=preview(positions([1,3,4]))
        self.assertFalse(a['still_possible'])
        self.assertIn("corners",a['explanation'])
        b=preview(positions([0,2,6,8,1,7]))
        self.assertFalse(b['still_possible'])
        self.assertIn("periodic",b['explanation'])
