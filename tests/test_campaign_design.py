"""Exercise the public design API, its invariants and all printed commands."""
from fractions import Fraction
from hashlib import sha256
import json
import math
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
if __name__ == "__main__":
    sys.path.insert(0,str(ROOT))
from rockyscience.observability import interactive
from rockyscience._tui_sources import _FILES, check_sources

IDS = ("PQ05","PI05","PW05","PD05")


def forward(name,*args):
    return json.loads(interactive(name+" "+json.dumps({"forward":args})))


class CampaignDesign(unittest.TestCase):
    def test_bundled_bytes(self):
        check_sources()
        for module in ("manybody","impedance","birefringence","dynamics"):
            path="observability/"+module+".py"
            data=(ROOT/"rockyscience"/path).read_bytes()
            self.assertEqual(sha256(data).hexdigest(),_FILES[path])
            self.assertIn("!rockyscience/"+path,(ROOT/".dockerignore").read_text().splitlines())

    def test_catalogue(self):
        fields=("distinct_signatures","real_rank_at_uniform","peak_multiplicity","occupied")
        for i,key in zip(IDS,fields):
            with self.subTest(i=i):
                self.assertIn(i,interactive(""))
                command,header,value=interactive(i.lower()).splitlines()
                self.assertIn("simulated design only",header)
                self.assertIn(key,json.loads(value))
                self.assertEqual(interactive(command.removeprefix("design ")).splitlines(),[header,value])
                self.assertIn("simulate(",interactive(i+" help"))
                self.assertIn(key,json.loads(interactive(i+' {"queries":[]}').splitlines()[-1]))

    def test_quantum_zero_coupling_and_width(self):
        args=[[0,0,0],1.,.5,[0,0,0],.4,0.,0,[0.]]
        a=forward("PQ05",*args)
        b=forward("PQ05",*args,.3)
        self.assertAlmostEqual(a["entropy"],3*math.log(2),places=12)
        self.assertAlmostEqual(a["spectrum"][0],2*b["spectrum"][0],places=12)
        self.assertGreater(b["spectrum"][0],0.)
        for bad in (args[:-1],args+[.15,.15],args[:-1]+[[0.]*65]):
            with self.assertRaises(ValueError):forward("PQ05",*bad)

    def test_impedance_derivative_and_heat(self):
        args=[[1.]*36,[.35]*36,.4,[0,7]]
        a=forward("PI05",*args,True,[1])
        self.assertAlmostEqual(complex(*a["response"][0][7]),complex(*a["response"][1][0]))
        self.assertAlmostEqual(a["heat"]["1"][0][1],a["heat"]["1"][1][0])
        h=1e-5
        voltages=[]
        for delta in (-h,h):
            args[0][0]=1.+delta
            y=forward("PI05",*args)
            voltages.append(complex(*y["response"][0][0]))
        derivative=(voltages[1]-voltages[0])/(2*h)
        self.assertLess(abs(derivative-complex(*a["gradient"][0][0][0])),1e-7)

    def test_film_energy(self):
        z=forward("PW05",[2,4,1,3,0],512.,1,0)
        self.assertAlmostEqual(z["reflection"]+z["stokes"][0],1.,places=11)
        self.assertLessEqual(z["power"],z["stokes"][0])

    def test_collision_energy(self):
        m=[1,2,3,5]
        y=forward("PD05",m,112,0,[1,2])
        v=[Fraction(*pair) for pair in y["v"]]
        self.assertEqual(sum(a*b*b for a,b in zip(m,v)),sum(a*b*b for a,b in zip(m,[37,-27,19,-32])))
        l,h=map(lambda p:Fraction(*p),y["cell"])
        self.assertTrue(l<=Fraction(1,2)<h)

    def test_json_bounds(self):
        for cmd in ('PW05 {"queries":[],"queries":[]}', 'PQ05 {"queries":[],"forward":[]}',
                    'PD05 {"queries":[{"end":0,"time":80},{"end":1,"time":15}]}',
                    'PI05 {"queries":[{"port":true,"w":0.4}]}','PQ05 {"queries":[{"q":0,"band":5}]}',
                    'PW05 {"queries":[{"channel":18}]}','PD05 {"forward":[[1,2,3,5],112,0,[1,0]]}',
                    'PI05 {"queries":[{"port":0,"w":NaN}]}','PD05 '+('x'*16385),
                    'PD05 {"queries":'+('['*2000)+(']'*2000)+'}'):
            with self.subTest(cmd=cmd[:48]),self.assertRaises(ValueError):
                interactive(cmd)
        with self.assertRaisesRegex(ValueError,"64 KiB"):
            forward("PI05",[1]*36,[.35]*36,.4,None,True)

    def test_guide_in_terminal(self):
        cmds=[s for s in (ROOT/"CAMPAIGN.md").read_text().splitlines() if s.startswith("design ")]
        self.assertEqual(len(cmds),16)
        p=subprocess.run([sys.executable,"-SB","-m","rockyscience","tui"],cwd=ROOT,
                         input="\n".join(cmds+["quit",""]),text=True,capture_output=True,timeout=30)
        self.assertEqual(p.returncode,0,p.stderr+p.stdout)
        self.assertEqual(p.stdout.count("simulated design only"),8)
        self.assertIn('"stokes"',p.stdout)
        self.assertIn('"response"',p.stdout)


if __name__=="__main__":
    unittest.main()
