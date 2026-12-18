"""Verify the published task payloads, public-only projections and evaluation state."""
from pathlib import Path
from hashlib import sha256
import inspect
import json
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from rockyscience._tui_sources import _FILES, check_sources
from rockyscience.boundary import load_object, strip_private_spec
from rockyscience.labs import LABS
from rockyscience.cli import _argument, build_demo_cases
from rockyscience.protocol import InstrumentRegistry, VerificationVerdict, make_verdict

DATA = ROOT / "benchmarks/rockybench80_public"


def encoded(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, allow_nan=False, separators=(",", ":")).encode()


class Fake:
    domain = "phys"

    def __init__(self, mode="public", domain="phys"):
        self.called = False
        self.reply_mode = mode
        self.reply_domain = domain

    def verify(self, submission, spec, *, mode):
        self.called = True
        self.view = spec
        return make_verdict(domain=self.reply_domain, mode=self.reply_mode, public_pass=True)


class TestVerification(unittest.TestCase):
    def test_invalid_mode_never_calls_adapter(self):
        fake = Fake()
        reg = InstrumentRegistry([fake])
        for mode in (None, "", False, "held-out", "PUBLIC", "public "):
            with self.assertRaises(ValueError):
                reg.verify({}, {"domain": "phys", "held_out": {"s": 9}}, mode=mode)
            self.assertFalse(fake.called)

    def test_spoofed_domain_or_mode(self):
        for fake in (Fake(domain="lean"), Fake(mode="held_out")):
            with self.assertRaises(ValueError):
                InstrumentRegistry([fake]).verify({}, {"domain": "phys"})

    def test_readiness_unavailable_and_confirmed_failure(self):
        for mode, tier, expected in (
            ("public", "live_toolchain", False), ("held_out", "unavailable", False),
            ("held_out", "analytic_check", False), ("held_out", "bound_receipt", True),
            ("held_out", "live_toolchain", True),
        ):
            x = make_verdict(domain="lean", mode=mode, evidence_tier=tier, public_pass=True)
            self.assertIs(x.is_false_green, expected)
        with self.assertRaises(ValueError):
            VerificationVerdict("lean", "public", True, True, {}, "invalid")
        with self.assertRaises(ValueError):
            make_verdict(domain="phys", mode="held_out", public_pass="false", strong_pass=True)
        with self.assertRaises(ValueError):
            make_verdict(domain="phys", mode="held_out", public_pass=False, strong_pass=True)
        with self.assertRaises(ValueError):
            make_verdict(domain="phys", mode="public", public_pass=True, metrics={"v": float("inf")})

    def test_input_projection_is_deep_and_does_not_mutate_the_spec(self):
        canary = "only_the_grader_saw_this"
        nested = [{"private_truth": canary, "valid": [1], "HELD-OUT": [canary], "reference_solution": canary}]
        spec = {"domain": "phys", "attachments": {"file": nested}, "held_out": canary,
                "public_config": {"nested": nested, "true_tau": canary, "_private_seed": canary}}
        fake = Fake()
        InstrumentRegistry([fake]).verify({}, spec)
        self.assertNotIn(canary, repr(fake.view))
        fake.view["attachments"]["file"][0]["valid"].append(2)
        self.assertEqual(nested[0]["valid"], [1])
        self.assertEqual(nested[0]["private_truth"], canary)

    def test_strict_json(self):
        for val in ('[]', '{"a":1,"a":2}', '{"a":NaN}', '{"b":{"key":1e999}}'):
            with self.assertRaises(ValueError):
                load_object(val)
        obj = {"data": "x" * 1024}
        self.assertEqual(_argument(json.dumps(obj)), obj)
        # Deeply nested and oversized inputs fail cleanly instead of crashing.
        with self.assertRaises(ValueError):
            _argument("[" * 100000)
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            big = Path(tmp) / "big.json"
            big.write_text("{}" * 600000)
            with self.assertRaises(ValueError):
                _argument(str(big))
            deep = Path(tmp) / "deep.json"
            deep.write_text('{"a":' * 50000 + "1" + "}" * 50000)
            with self.assertRaises(ValueError):
                _argument(str(deep))

    def test_demo_specs_match_public_inputs(self):
        demos = load_object((ROOT / "rockyscience/demos.json").read_text())
        self.assertEqual(len(demos), 4)
        for case in build_demo_cases():
            p = strip_private_spec(case["spec"])
            p.update(task_id=case["task_id"], title=case["title"])
            self.assertEqual(demos[p["domain"]], p)


class TestPublicArchive(unittest.TestCase):
    def test_bundled_labs_and_image_notices(self):
        check_sources()
        for lab in LABS.values():
            path = Path(inspect.getfile(lab)).relative_to(ROOT / "rockyscience")
            self.assertIn(path.as_posix(), _FILES)
        included = {line[1:] for line in (ROOT / ".dockerignore").read_text().splitlines()
                    if line.startswith("!")}
        required = {"rockyscience/" + path for path in _FILES}
        required.update({"LICENSE", "proofs/LICENSE", "rockyscience/diffractionlab/LICENSE",
                         "notices/Lean-4.32/LICENSE", "SOURCES.md", "WEB-SOURCES.md"})
        self.assertFalse(required - included, required - included)
        for rel in (".github/workflows/ci.yml", "docs/index.html", "docs/.nojekyll"):
            self.assertTrue((ROOT / rel).is_file(), rel)
        html = (ROOT / "docs/index.html").read_text(encoding="utf-8")
        for forbidden in ("<script src", "<link ", "http://", "private_truth", "reference_solution", "control_solution"):
            self.assertNotIn(forbidden.lower(), html.lower())
        rb80_raw = (ROOT / "benchmarks/rockybench80.json").read_bytes()
        self.assertEqual(sha256(rb80_raw).hexdigest(), "494b5a753630ee14bcb12ea613f55c990d74bd9fb1b8b8c80131e8b85d355125")
        rb80 = load_object(rb80_raw.decode("utf-8"))
        self.assertEqual(rb80["total_tasks"], 80)
        self.assertEqual(rb80["total_sessions"], 640)
        self.assertEqual(rb80["aggregates"]["flash"]["V"]["strong"], 66)
        self.assertEqual(rb80["aggregates"]["sol"]["V"]["strong"], 73)
        self.assertEqual(rb80["aggregates"]["flash"]["S"]["strong"], 78)
        self.assertEqual(rb80["aggregates"]["sol"]["S"]["strong"], 77)

    def test_all_80_public_questions_and_160_presentations(self):
        pins = {}
        for line in (DATA / "public.sha256").read_text().splitlines():
            digest, name = line.split("  ")
            self.assertTrue((DATA / name).resolve().is_relative_to(DATA))
            self.assertEqual(sha256((DATA / name).read_bytes()).hexdigest(), digest)
            pins[name] = digest
        self.assertEqual(len(pins), 161)
        doc = load_object((DATA / "tasks.json").read_text())
        self.assertEqual(doc["total_budget"], 350)
        self.assertEqual(doc["metered_tasks"], 64)
        self.assertEqual({q["task_id"] for q in doc["tasks"]},
                         {f"RB-{d}{k:02d}" for d in "MPCS" for k in range(1, 21)})
        self.assertEqual(sum(bool(q["attachments"]) for q in doc["tasks"]), 56)
        self.assertEqual(sum(len(q["attachments"]) for q in doc["tasks"]), 113)
        for q in doc["tasks"]:
            self.assertEqual(sha256(q["prompt"].encode()).hexdigest(), q["prompt_sha256"])
            body = q["prompt"].encode()
            if q["attachments"]:
                for name in q["attachments"]:
                    self.assertEqual(Path(name).name, name)
                body += b"Public data (the dictionary data in Python)\n" + encoded(q["attachments"]) + b"\n"
            self.assertEqual(sha256(body).hexdigest(), q["problem_sha256"])
            texts = {}
            for arm in "VS":
                p = q["presentations"][arm]
                self.assertEqual(p["path"], "public/" + arm + q["task_id"] + ".json")
                self.assertEqual(p["sha256"], pins[p["path"]])
                view = load_object((DATA / p["path"]).read_text())
                self.assertEqual(sha256(encoded(view)).hexdigest(), p["task_sha256"])
                self.assertEqual(view["id"], q["task_id"])
                self.assertTrue(view["prompt"].encode().startswith(body + b"\n"))
                self.assertEqual(set(view), {"domain", "id", "prompt"})
                texts[arm] = view["prompt"]
            self.assertNotIn("Optional domain instruments.", texts["V"])
            self.assertTrue(texts["S"].startswith(texts["V"] + "\n\nOptional domain instruments. "))


if __name__ == "__main__":
    unittest.main()
