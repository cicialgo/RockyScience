"""Small offline experiments. Each session owns its observations and one final claim."""
from __future__ import annotations

from hashlib import sha256
import json

from .boundary import load_object
from .delivery import Delivery
from .force_lab import ForceLab
from .proof_lab import ProofLab
from .rig_lab import RigLab
from .source_lab import SourceLab
from .magnetlab import MagnetLab
from .diffractionlab import DiffractionLab

LABS = {"rig": RigLab, "force": ForceLab, "proof": ProofLab, "source": SourceLab,
        "magnet": MagnetLab, "diffraction": DiffractionLab}
MENU = """Public experiments   |   new lab starts a fresh session
  lab magnet    Design a scan policy resilient to one wrong reading
  lab diffraction  Move one exposure to reveal a hidden pattern
  lab rig       Identify a resonator array in two readings and predict its power
  lab force     Choose nine sites to fit a synthetic force field
  lab source    Read three reports and choose a fourth under three source networks
  lab proof     Check a lemma and its main claim with the local Lean compiler
  lab proof MX03   Try a fixed public statement (MX01 through MX06)
  guide         Show an example sequence without running it
  status        Review the task and current observations
  acquire OBJ   Spend one observation on the selected lab
  probe OBJ     Run a local calculation without spending an observation
  check OBJ     Test a claim against this public experiment
  submit OBJ    Recheck, bind a passing claim to its readings and close the lab
  submit_verified SHA256   Recheck a proof saved by check in this lab and close it
  receipt       Inspect the committed claim and hashes
  replay        Recreate readings and recheck any committed claim
All observations are synthetic. No model calls, saved files or benchmark scores."""


def _digest(value):
    encoded = json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return sha256(encoded.encode("ascii")).hexdigest()


class LabSession:
    """Only successful measurements and the verified final claim enter the trace."""

    def __init__(self, name, *, proof_task=None):
        if name not in LABS:
            raise ValueError("Select a lab from " + ", ".join(sorted(LABS)) + ".")
        if proof_task is not None and (name != "proof" or type(proof_task) is not str
                                      or proof_task not in {f"MX{k:02d}" for k in range(1, 7)}):
            raise ValueError("Only the proof lab accepts a task ID. Use MX01 through MX06.")
        self.name = name
        self._proof_task = proof_task
        self.experiment = LABS[name]() if proof_task is None else ProofLab(proof_task)
        label = f"LAB-{name.upper()}" + (f"-{proof_task}" if proof_task else "")
        self.delivery = Delivery(label, self.experiment.fields)
        self.reads = []
        # The selector names exact file bytes. Only this session can supply them.
        self._verified: dict[str, tuple[bytes, str]] = {}
        self._receipt = None

    def guide(self):
        if self.name == "rig":
            return ['lab rig', 'probe {"op":"design"}', 'acquire {"action":3}',
                    'probe {"op":"candidates"}', 'probe {"op":"design"}',
                    'acquire {"action":4}', 'probe {"op":"candidates"}',
                    'probe {"op":"simulate","order":[2,4,0,3,1,5]}',
                    'check {"order":[2,4,0,3,1,5],"power":0.002845}',
                    'submit {"order":[2,4,0,3,1,5],"power":0.002845}',
                    'receipt', 'replay']
        if self.name == "proof":
            if self._proof_task:
                return ["lab proof " + self._proof_task, "status",
                        'probe {"search":"Nat"}', 'probe {"lemma":"skip"}',
                        'check {"lemma":"skip","claim":"skip"}']
            return ['lab proof', 'probe {"search":"Nat.add_right_comm"}',
                    'probe {"lemma":"simp"}',
                    'probe {"goals":{"lemma":"simp","claim":"rw [aux a, aux b]"}}']
        return self.experiment.example()

    def status(self):
        state = {"lab": self.name, "state": "closed" if self._receipt else "open",
                 "instructions": self.experiment.describe(), "fields": sorted(self.experiment.fields),
                 "readings": [load_object(out) for _, out in self.reads]}
        if self.name == "proof":
            state["verified_sha256"] = list(self._verified)
        return state

    def perform(self, cmd, arg):
        if cmd in ("receipt","replay","status"):
            if arg:
                raise ValueError(f"Use {cmd} without arguments.")
            return getattr(self,cmd)()
        if self._receipt:
            raise ValueError("Lab closed. Use receipt, replay or begin a new lab.")
        expected = None
        if cmd == "submit_verified":
            if self.name != "proof" or arg not in self._verified:
                raise ValueError("Choose a verified SHA256 from status in the current proof lab.")
            raw, expected = self._verified[arg]
            if sha256(raw).hexdigest() != arg:
                raise ValueError("Stored proof bytes differ. No submission.")
            arg = raw.decode("utf-8")
        elif cmd not in ("acquire","probe","check","submit"):
            raise ValueError("Unknown laboratory operation.")
        obj = load_object(arg)
        if cmd == "acquire":
            result = self.experiment.acquire(obj)
            self.reads.append((arg, json.dumps(result, allow_nan=False, sort_keys=True)))
            return result
        if cmd == "probe":
            return self.experiment.probe(obj)
        if obj.keys() != self.experiment.fields:
            raise ValueError("Expected exactly " + ", ".join(sorted(self.experiment.fields)))
        raw = arg.encode("utf-8")
        verdict = self.experiment.check(obj, raw=raw) if self.name == "proof" else self.experiment.check(obj)
        if self.name == "proof" and verdict.get("pass") is True:
            if verdict.get("task_id") != (self._proof_task or "DEMO-LEAN-01"):
                raise ValueError("The proof check belongs to a different task.")
        if cmd == "check":
            if self.name == "proof" and verdict.get("pass") is True:
                key = sha256(raw).hexdigest()
                draft = (raw, _digest(verdict))
                if self._verified.setdefault(key, draft) != draft:
                    raise ValueError("Proof diagnostics changed. The original draft was retained.")
                return dict(verdict, verified_sha256=key)
            return verdict
        if verdict.get("pass") is not True:
            raise ValueError("Public check did not pass. Lab remains open. " +
                             json.dumps(verdict, ensure_ascii=True, allow_nan=False))
        digest = _digest(verdict)
        if expected is not None and digest != expected:
            raise ValueError("Recompiled proof differs from the selected check. No submission.")
        saved = self.delivery.write("result.json", raw)
        self.delivery.finish()
        record = dict(saved.receipt(), observations=len(self.reads),
                      readings_sha256=_digest(self.reads), check_sha256=digest)
        if self.name == "proof":
            record.update(statement_id=verdict["task_id"], template_sha256=verdict["template_sha256"],
                          compiled=verdict["compiled"], axioms_sha256=_digest(verdict["details"]["axioms"]))
        self._receipt = dict(record, trace_sha256=_digest(record))
        self._verified.clear()
        return self.receipt()

    def receipt(self):
        saved = self.delivery.saved
        if self._receipt is None or saved is None:
            raise ValueError("No accepted lab claim yet.")
        if (saved.receipt().items() - self._receipt.items()
                or _digest(self.reads) != self._receipt["readings_sha256"]
                or _digest({k:v for k,v in self._receipt.items() if k!="trace_sha256"})
                   != self._receipt["trace_sha256"]):
            raise ValueError("Receipt integrity check failed.")
        return {"scope":"public teaching check", "answer":saved.raw.decode("utf-8"),
                "receipt":dict(self._receipt)}

    def replay(self):
        copy = LabSession(self.name, proof_task=self._proof_task)
        for raw, _ in self.reads:
            copy.perform("acquire",raw)
        if copy.reads != self.reads:
            raise ValueError("Measurement replay differs.")
        result = {"measurements_reproduced":len(self.reads), "claim_rechecked":False}
        if self._receipt is not None:
            original = self.receipt()
            if copy.perform("submit",original["answer"]) != original:
                raise ValueError("Rechecked claim differs.")
            result.update(claim_rechecked=True, trace_sha256=self._receipt["trace_sha256"])
        return result
