"""End-to-end tests for the eight forward instruments in the main terminal."""
import hashlib
import math
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

NAMES=("rig","ring","topology","optical","wave","thermal","spin","flow")
ROOT=Path(__file__).resolve().parents[1]
CHAIN=dict(op="topology",theta=[.03,-.02,.01,.04],defect=3,site=8,freq=7)
STACK=dict(op="optical",thickness=[80,60]*12,wavelength=575,angle=30,pol="s")
RIG=dict(op="rig",order=list(range(6)),loads=[0]*6,omega=1)
RING=dict(op="ring",trial=3,theta=[1]+[0]*12)


def call(items,root=ROOT,env=None):
    raw="\n".join("probe forward "+json.dumps(x) if type(x) is dict else x for x in items)+"\nquit\n"
    return subprocess.run([sys.executable,"-SB","-m","rockyscience","tui"],cwd=root,input=raw,text=True,
                        capture_output=True,timeout=10,env=env if env is not None else {"HOME":"/nonexistent"})


def results(r):
    return [json.loads(x[2:]) for x in r.stdout.splitlines() if x.startswith("| {")]


class Probes(unittest.TestCase):
    def test_rig_and_load(self):
        p=call([RIG,dict(RIG,loads=[.2]+[0]*5)])
        self.assertEqual(p.returncode,0,p.stderr)
        a,b=results(p)
        for r in (a,b):
            self.assertTrue(r["consistent"])
            self.assertEqual(len(r["displacement_re_im"]),7)
            self.assertLess(r["force_balance_max"],1e-10)
        self.assertNotEqual(a["displacement_re_im"][0],b["displacement_re_im"][0])

    def test_all_trials(self):
        p=call([dict(RING,trial=t,theta=[.85]+[.3,-.2]*6) for t in range(4)])
        self.assertEqual(p.returncode,0,p.stderr)
        rows=results(p)
        self.assertEqual(len(set(r["u19"] for r in rows)),4)
        for r in rows:
            self.assertTrue(r["consistent"])
            self.assertEqual([len(x) for x in r["stations"]],[8]*4)
            self.assertLess(r["decimal_max"],2e-12)

    def test_walkthrough(self):
        p=call(["help",{"op":"guide"}])
        self.assertEqual(p.returncode,0)
        guide=results(p)[0]["examples"]
        self.assertEqual(guide[:4],[RIG,RING,CHAIN,STACK])
        self.assertEqual(tuple(q["op"] for q in guide),NAMES)

    def test_error_recovery(self):
        bad=[dict(RIG,omega=True),dict(RIG,order=[1]*6),dict(RIG,loads=[-1]*6),
             dict(RING,trial=False),dict(RING,theta=[1]*13),dict(RING,extra=1),
             'probe forward {"op":"rig","op":"ring"}','probe forward {"op":NaN}',
             'submit {}','example ../rig','probe forward []','probe forward {}','rig @input','tour x']
        p=call(bad+[RING])
        self.assertEqual(p.returncode,1)
        self.assertEqual(p.stdout.count("| Error:"),len(bad))
        self.assertTrue(results(p)[0]["consistent"])

    def test_clean_workspace(self):
        with tempfile.TemporaryDirectory() as temp:
            home=Path(temp)
            pkg=home/"packs"/"bad"
            pkg.mkdir(parents=True)
            (pkg/"pack.toml").write_text("deliberately invalid")
            before=sorted(home.rglob("*"))
            r=call([RIG],env={"HOME":temp,"ROCKYSCIENCE_HOME":temp})
            self.assertEqual(r.returncode,0,r.stderr)
            self.assertEqual(before,sorted(home.rglob("*")))

    def test_module_shadow_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            dst = Path(temp) / "copy"
            tree = dst / "rockyscience"
            shutil.copytree(ROOT / "rockyscience", tree, ignore=shutil.ignore_patterns("__pycache__"))
            for name in ("packs/pack.toml","packs/__init__.py","forward/spin.pyc","forward/rig.so"):
                with self.subTest(path=name):
                    shadow = tree/name
                    shadow.write_bytes(b"")
                    self.assertEqual(call(["tour"], root=dst).returncode, 2)
                    shadow.unlink()

    def test_modified_pack_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            dst=Path(temp)/"copy"
            shutil.copytree(ROOT/"rockyscience",dst/"rockyscience",ignore=shutil.ignore_patterns("__pycache__"))
            f=dst/"rockyscience/forward/rig.py"
            f.write_bytes(f.read_bytes()+b"\n")
            r=call([RIG],root=dst)
            self.assertNotEqual(r.returncode,0)
            self.assertIn("Unexpected terminal source bytes",r.stdout)

    def test_corrupt_outputs_detected(self):
        from rockyscience.forward import instrument
        adapter=instrument.Forward()
        with patch.object(instrument.rig,"simulate",return_value=[0j]*7):
            self.assertFalse(adapter.probe(RIG)["consistent"])
        with patch.object(instrument.ring,"simulate",return_value=[0.0]*33):
            self.assertFalse(adapter.probe(RING)["consistent"])
        for mode in ("public","held_out"):
            verdict=adapter.verify({}, {}, mode=mode)
            self.assertFalse(verdict.public_pass or verdict.strong_pass)

    def test_no_changes(self):
        for k,h in (("wave","765a0b20fca570110f230d4d0101ff184293dc3cc54e019d7ea2c56641a5ea95"),
                    ("thermal","6b0a9361c650026d8a10267c3bc9abd047cfeab922e0a0d000dc69ca2be0b380"),
                    ("spin","ef09084274e548579b7f0b8066294a1af4e20ea014be28f00a5ddab7f513bdf9"),
                    ("flow","2be2cb8f4afe14184696214c21ce0af2337e8c34cb2c8dcc084ddcb64194e07d"),
                    ("topology","4915a2e23f72afaf3d8286e81ef0c32fcef6122d8c6c2ec12ea16948e921ccd7"),
                    ("optical","85bf702f4de84f2724000f9ad737919f6bc4b35ef140d1b872f7db0f34cb05f4"),
                    ("rig","1855f875ad8e249733fdabb957eacbad31b31b32b79ad2c1b0406398f55d61af"),
                    ("ring","085ffdb841ab1c875b5c05fd0782696f8914955eaed82b814f543d553504daa8")):
            self.assertEqual(hashlib.sha256((ROOT/f"rockyscience/forward/{k}.py").read_bytes()).hexdigest(),h)


    def test_new_subcommands(self):
        for q in (CHAIN,STACK):
            other={k:v for k,v in q.items() if k!="op"}
            p=call([q,q["op"]+" "+json.dumps(other)])
            self.assertEqual(p.returncode,0,p.stderr)
            first,second=results(p)
            self.assertEqual(first,second)
            self.assertTrue(first["consistent"])
            self.assertEqual(first["one_sided"],[])
            self.assertLess(first["scaled_max"],1)
            self.assertLess(first["derivative_max"],2e-8)

    def test_chain_extremes(self):
        requests=[dict(CHAIN,theta=[.1,-.1]*2,defect=d,site=s,freq=f)
                  for d in (0,11) for s in (0,23) for f in (2,18)]
        p=call(requests)
        self.assertEqual(p.returncode,0,p.stderr)
        self.assertEqual(len(results(p)),8)
        for r in results(p):
            self.assertLess(r["green_re_im"][1],0)
            self.assertEqual(r["one_sided"],[0,1,2,3])
            self.assertLess(r["spectral_residual"],2e-11)
            self.assertTrue(r["consistent"])
            for g,fd in zip(r["analytic_re_im"],r["finite_re_im"]):
                self.assertLess(abs(complex(*g)-complex(*fd)),2e-8+2e-7*abs(complex(*fd)))

    def test_stack_extremes(self):
        requests=[dict(STACK,thickness=[0,1000]*12,pol=pol,wavelength=w,angle=a)
                  for pol in ("s","p") for w in (350,850) for a in (0,60)]
        p=call(requests)
        self.assertEqual(p.returncode,0,p.stderr)
        self.assertEqual(len(results(p)),8)
        for r in results(p):
            self.assertTrue(r["consistent"])
            self.assertLess(r["flux_residual"],2e-10)
            self.assertEqual(r["one_sided"],list(range(24)))
            self.assertEqual(len(r["finite_per_nm"]),24)
            for g,fd in zip(r["analytic_per_nm"],r["finite_per_nm"]):
                self.assertLess(abs(g-fd),2e-9+2e-6*abs(fd))

    def test_all_layers_removed(self):
        p=call([dict(STACK,thickness=[0]*24,wavelength=550,angle=0,pol=pol) for pol in ("s","p")])
        self.assertEqual(p.returncode,0,p.stderr)
        for r in results(p):
            self.assertAlmostEqual(r["reflectance"],((1-1.520)/(1+1.520))**2,places=13)
            self.assertLess(max(abs(x) for x in r["analytic_per_nm"]),1e-12)

    def test_new_input_rejections(self):
        bad=[dict(CHAIN,theta=[0]*3),dict(CHAIN,theta=[.1001]*4),dict(CHAIN,defect=12),
             dict(CHAIN,defect=-1),dict(CHAIN,site=True),dict(CHAIN,site=24),
             dict(CHAIN,freq=1),dict(CHAIN,freq=19),dict(STACK,thickness=[0]*23),
             dict(STACK,thickness=[-1]*24),dict(STACK,thickness=[1001]*24),
             dict(STACK,angle=True),dict(STACK,angle=61),dict(STACK,wavelength=349),
             dict(STACK,wavelength=851),dict(STACK,pol="P"),dict(STACK,extra=1),
             'topology {"op":"optical"}','optical {"angle":1,"angle":2}']
        p=call(bad+[CHAIN,STACK])
        self.assertEqual(p.returncode,1)
        self.assertEqual(p.stdout.count("| Error:"),len(bad))
        self.assertEqual([r["op"] for r in results(p)],["topology","optical"])

    def test_derivative_corruption(self):
        from rockyscience.forward import instrument
        adapter=instrument.Forward()
        fake=instrument.topology.simulate(CHAIN["theta"],CHAIN["defect"],CHAIN["site"],CHAIN["freq"])
        fake[1][0]+=1e-3
        with patch.object(instrument.topology,"simulate",return_value=fake):
            r=adapter.probe(CHAIN)
            self.assertFalse(r["consistent"])
            self.assertLess(r["forward_error"],2e-11)
            self.assertEqual(r["worst_scaled_index"],0)
        fake=instrument.optical.simulate(STACK["thickness"],STACK["wavelength"],STACK["angle"],STACK["pol"])
        fake[1][-1]-=1e-4
        with patch.object(instrument.optical,"simulate",return_value=fake):
            r=adapter.probe(STACK)
            self.assertFalse(r["consistent"])
            self.assertLess(r["forward_error"],2e-10)
            self.assertEqual(r["worst_scaled_index"],23)

    def test_toml_fallback_and_syntax(self):
        import ast
        for source in (ROOT/"rockyscience").rglob("*.py"):
            ast.parse(source.read_text(encoding="utf-8"),feature_version=(3,10))
        import rockyscience.loader as loader
        from rockyscience import InstrumentRegistry
        with patch.object(loader,"tomllib",None):
            registry=InstrumentRegistry(include_user=False)
            from rockyscience import terminal, DOMAINS
            self.assertEqual(registry.domains(),DOMAINS)
            registry=terminal._Session({}).registry
            self.assertEqual(registry.domains(),DOMAINS+("forward",))
            self.assertEqual(registry.adapter("forward").status(ROOT).capabilities,NAMES)
            self.assertTrue(registry.probe("forward",CHAIN)["consistent"])
            self.assertTrue(registry.probe("forward",STACK)["consistent"])
            # Unsupported value shapes fail loudly instead of becoming strings.
            with self.assertRaises(ValueError):
                loader._parse_simple_toml('[pack]\nname = "x"\ndomain = "phys"\nmetadata = ["a", "b"]\n')
            self.assertEqual(
                loader._parse_simple_toml('[pack]\nname = "x"\ndomain = "phys"\nflag = true\n'),
                {"name": "x", "domain": "phys", "flag": True},
            )


    def test_tour_and_editable_input(self):
        cases=results(call([{"op":"guide"}]))[0]["examples"]
        session=call(["tour"]+["example "+q["op"] for q in cases])
        self.assertEqual(session.returncode,0,session.stderr)
        self.assertEqual(sum(s.endswith("   OK") for s in session.stdout.splitlines()),8)
        ready=results(session)
        self.assertEqual([r["op"] for r in ready],list(NAMES))
        lines=[s for s in session.stdout.splitlines() if " {" in s and s.split(" ")[0] in NAMES]
        self.assertEqual(len(lines),8)
        self.assertEqual(results(call(lines)),ready)
        self.assertEqual(results(call(cases)),ready)
    def test_all_example_columns(self):
        from rockyscience.forward.instrument import Forward
        adapter=Forward()
        cases=adapter.probe({"op":"guide"})["examples"][4:]
        total=0
        for q,n,outputs in zip(cases,[12,38,11,48],[4,50,6,24]):
            for col in range(n):
                with self.subTest(name=q["op"],coordinate=col):
                    result=adapter.probe(dict(q,column=col))
                    self.assertTrue(result["consistent"],result)
                    self.assertLessEqual(result["scaled_max"],1)
                    self.assertEqual(result["column"],col)
                    self.assertEqual(len(result.get("analytic",result.get("analytic_re_im"))),outputs)
                    total+=outputs
        self.assertEqual(total,3166)

    def test_uniform_diffraction(self):
        for n in (2,9,48):
            p=call([dict(op="wave",p=[0]*n,q=[0]*n,x=[0]*n,k=.5,column=3*n-1)])
            self.assertEqual(p.returncode,0,p.stderr)
            result=results(p)[0]
            self.assertTrue(result["consistent"])
            for value in result["field_re_im"]:
                self.assertLess(abs(complex(*value)-1),1e-12)
            self.assertLess(result["power_residual"],1e-10)

    def test_uniform_slab(self):
        for col in (0,9,12,37):
            r=results(call([dict(op="thermal",theta=[.01]*14,initial=[.125]*10,ambient=[.125,.125],
                                power=[0]*24,column=col)]))[0]
            self.assertTrue(r["consistent"])
            self.assertTrue(r["one_sided"])
            self.assertEqual(r["temperatures"],[[.125]*10]*5)

    def test_spin_identity(self):
        result=results(call([dict(op="spin",theta=[1,0,0,0,0],pulse=[[0,0]]*40,column=4)]))[0]
        self.assertTrue(result["consistent"])
        self.assertTrue(result["one_sided"])
        self.assertEqual(result["state"],[1,0,0,0,0,0])

    def test_scalar_flow(self):
        for sign in (-1,0,1):
            # Prescribe constant u = sign. All pair coupling terms vanish.
            p=[sign*(1+.36+.12*math.sin(j*math.pi/6)) for j in range(24)]
            r=results(call([dict(op="flow",a=[1]*24,pressure=p,column=47)]))[0]
            self.assertTrue(r["consistent"],r)
            self.assertLess(max(abs(v-sign) for v in r["velocity"]),1e-12)

    def test_corrupted_derivatives(self):
        from rockyscience.forward.instrument import Forward,laboratory as lab
        adapter=Forward()
        inputs=adapter.probe({"op":"guide"})["examples"][4:]
        def alter(fn,key):
            def modified(*args,**kwargs):
                out=fn(*args,**kwargs)
                if key=="wave":out[3][0][1]+=.005j
                if key=="thermal":out[1][0][0][14]+=.002
                if key=="spin":out["du"][0][2]+=.01
                if key=="flow":out["dp"][0][0]+=.001
                return out
            return modified
        for q,module in zip(inputs,(lab.wave,lab.thermal,lab.spin,lab.flow)):
            with self.subTest(q=q["op"]),patch.object(module,"simulate",alter(module.simulate,q["op"])):
                result=adapter.probe(q)
                self.assertFalse(result["consistent"])
                self.assertGreater(result["scaled_max"],1)
                self.assertLess(result["forward_error"],1e-9)

    def test_malformed_and_outside_inputs(self):
        w,t,s,f=results(call([{"op":"guide"}]))[0]["examples"][4:]
        bad=[dict(w,k=.499),dict(w,p=w["p"][:3]),dict(w,x=[10000]*4),dict(w,column=12),
             dict(t,power=[1.1]*24),dict(t,theta=[1]*14),dict(t,ambient=[True,.1]),dict(t,column=-1),
             dict(s,theta=[1,0,0,0,1]),dict(s,pulse=[]),dict(s,pulse=[[0,0]]*41),dict(s,rf=6),
             dict(s,column=True),dict(f,pressure=[13]*24),dict(f,a=[.01]*24),dict(f,y=1.1),
             dict(f,column=48),dict(f,extra=True),"example missing","tour extra"]
        session=call(bad+[w,t,s,f])
        self.assertEqual(session.returncode,1)
        self.assertEqual(session.stdout.count("| Error:"),len(bad))
        self.assertEqual([r["op"] for r in results(session)],list(NAMES[4:]))

    def test_guide_no_shared_state(self):
        from rockyscience.forward.instrument import Forward
        adapter=Forward()
        prior=adapter.probe({"op":"guide"})
        prior["examples"][-1]["a"][0]=.01
        self.assertEqual(adapter.probe({"op":"guide"})["examples"][-1]["a"][0],1)


    def test_state_survives_forward_checks(self):
        session = call(["list", "open RB-P02", "tour", "data rig_spec.json",
                        "paper 4", "example spin", "read A1", "replay",
                        "demo phys", 'submit {"mu":1}', 'race [{"mu":1},{"mu":2}]',
                        "tour", "vote tie", "receipt",
                        "lab rig", "example rig", "status",
                        "lab force", "example thermal", "status",
                        "lab source", RIG, "status", "lab proof", "example wave", "status"])
        self.assertEqual(session.returncode, 0, session.stdout)
        for line in ("80 verified tasks", "Reading history verified", "Human vote TIE",
                     "Public lab rig", "Public lab force", "Public lab source", "Public lab proof"):
            self.assertIn(line, session.stdout)
        self.assertEqual(session.stdout.count("   OK\n"), 16)
        self.assertNotIn("strong_pass", session.stdout)

    def test_invalid_data_is_never_a_command(self):
        failures = ["example ./rig.py", "probe forward @test", "probe forward " + "["*2000,
                    "probe forward " + json.dumps({"op":"rig","file":"../input"}),
                    'wave {"op":"spin"}', 'wave {"k":1e1000}', "wave "+"x"*65537,
                    "probe forward " + json.dumps({"op":"\u001b[2J"})]
        proc = call(failures + [RIG])
        self.assertEqual(proc.returncode, 1)
        self.assertEqual(proc.stdout.count("| Error:"), len(failures))
        self.assertNotIn("\u001b", proc.stdout)
        self.assertTrue(results(proc)[0]["consistent"])

    def test_unexpected_pack_not_imported(self):
        with tempfile.TemporaryDirectory() as temp:
            dst = Path(temp) / "copy"
            tree = dst / "rockyscience"
            shutil.copytree(ROOT / "rockyscience", tree, ignore=shutil.ignore_patterns("__pycache__"))
            pack = tree / "packs" / "unknown"
            pack.mkdir()
            (pack / "pack.toml").write_text('domain = "alien"\n')
            (pack / "instrument.py").write_text('raise Exception("imported unknown pack")\n')
            proc = call(["tour"], root=dst)
            self.assertEqual(proc.returncode, 2)
            self.assertNotIn("imported unknown pack", proc.stdout + proc.stderr)
            self.assertIn("Startup error", proc.stdout)

    @unittest.skipUnless(os.name == "posix", "Unix file modes and symlinks")
    def test_shared_checkout_cache_and_local_notes(self):
        with tempfile.TemporaryDirectory() as temp:
            dst = Path(temp) / "copy"
            tree = dst / "rockyscience"
            shutil.copytree(ROOT / "rockyscience", tree, ignore=shutil.ignore_patterns("__pycache__"))
            for path in [tree, tree / "forward", tree / "packs" / "physics_sim"]:
                path.chmod(0o775)
                (path / ".DS_Store").write_bytes(b"")
                (path / "work.tmp").write_bytes(b"")
            (tree / "forward" / "wave.py").chmod(0o664)
            (tree / "packs" / "draft").mkdir()
            for _ in range(2):
                run = subprocess.run([sys.executable,"-m","rockyscience","tui"],cwd=dst,
                                     input="tour\n",capture_output=True,text=True,timeout=10,
                                     env={"HOME":temp,"PYTHONNOUSERSITE":"1"})
                self.assertEqual(run.returncode,0,run.stdout+run.stderr)
                self.assertEqual(run.stdout.count("   OK\n"),8)
            self.assertTrue((tree / "forward" / "__pycache__").is_dir())

    @unittest.skipUnless(os.name == "posix", "Unix file modes and symlinks")
    def test_unsafe_source_path(self):
        with tempfile.TemporaryDirectory() as temp:
            dst = Path(temp) / "copy"
            tree = dst / "rockyscience"
            shutil.copytree(ROOT / "rockyscience", tree, ignore=shutil.ignore_patterns("__pycache__"))
            src = tree / "forward" / "spin.py"
            src.chmod(0o666)
            self.assertEqual(call(["tour"], root=dst).returncode, 2)
            src.chmod(0o644)
            saved = dst / "saved"
            src.rename(saved)
            src.symlink_to(saved)
            self.assertEqual(call(["tour"], root=dst).returncode, 2)


if __name__ == "__main__":
    unittest.main()
