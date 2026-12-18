"""Line-oriented, offline public workbench. All user input is data."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re
import secrets
import subprocess
import sys

from . import reader
from .boundary import load_object, strip_private_spec
from .delivery import Delivery
from ._tui_sources import check_sources
from .protocol import DOMAINS, InstrumentRegistry

HERE = Path(__file__).resolve().parent
DEFAULT_TASKS = HERE.parent / "benchmarks" / "rockybench80_public" / "tasks.json"
# Explicit --tasks paths may locate another copy of this published release.
PUBLIC_SHA256 = "fe340d6d1923a9be72ff0df0ee0ca6fee3bf9579cd05f868273c968b108ef571"
TASKS = {f"RB-{letter}{i:02d}": domain for letter, domain in
         (("M", "lean"), ("P", "phys"), ("C", "mlff"), ("S", "scholar")) for i in range(1, 21)}
LEAN_TEMPLATES = {"DEMO-LEAN-01": "DEMO-LEAN-01", **{f"RB-M0{i}": f"MX0{i}" for i in range(1, 7)}}
LIMIT = 65536
SCOPE = ("RockyBench-80 is a read-only archive. Benchmark measurements and grading require "
         "the separate evaluation environment.")
HELP = """Public release
  lab                      Browse six interactive teaching experiments
  lab rig                  Start with two synthetic measurements and C99 simulation
  lab proof [MX01..MX06]   Check both Lean statements and save verified drafts
  guide | status           Show the lab walkthrough or current observations
  acquire OBJECT           Spend one measurement (public labs only)
  paper [MARGIN]           Start the transit study with a fixed score gap
  read PASSAGE             Open one passage, e.g. read A1
  replay                   Recompute a reading study or lab claim
  list                     List the 80 RockyBench-80 tasks and their budgets
  open RB-P02              Select a task and show its question
  data rig_spec.json       Show one named attachment from the selected task
  view V | S | diff        Archived presentation or just the extra S instructions
Numerical experiments on your own inputs
  bound low 2 | both 2     Minimize worst-case integer error in a two-resistor circuit
  bound OBJECT             Enter finite targets, codes, budget and optional readings
  policy [help]            Check a decision tree, record readings and replay
  design [ID]              Preview a measurement plan or compare radio skies
  plan N2 2+1+1            Choose reports under shared errors, e.g. plan N2 2+1+1 10
  plan OBJECT              Choose measurements from a finite table of scenarios
  tour                     Run eight examples and compare independent checks
  example wave             Print an editable command and full result
  wave OBJECT              Change its inputs and repeat the calculation
  probe forward OBJECT     Use the same inputs with an explicit op field
  rig | ring | topology | optical | wave | thermal | spin | flow
Local instruments and public demos
  demo lean|phys|mlff|scholar   Select a demo and see its submission fields
  probe [DOMAIN] OBJECT    Run a built-in instrument on explicit JSON inputs
  check OBJECT             Test a draft in the active lab or demo
  submit OBJECT            Save a demo answer or verify and close a lab
  submit_verified SHA256   Recompile and submit a checked draft in lab proof
  receipt                  Inspect the last saved answer and its digest
  race [OBJECT,OBJECT]     Compare two unlabeled demo submissions, shuffled A/B
  vote A|B|tie|skip        Record a local choice and reveal the input order
  help | quit              One command per line. No file arguments or shell.
Example
  demo phys
  probe {"op":"kitaev_chain","mu":1}
  check {"mu":1}
  race [{"mu":1},{"mu":2}]
  vote A"""
RESIDUALS = {
    "rig": "force_balance_max", "ring": "decimal_max",
    "topology": "spectral_residual", "optical": "flux_residual",
    "wave": "power_residual", "thermal": "enthalpy_residual",
    "spin": "norm_residual", "flow": "work_residual",
}
EXAMPLES = {
    "lean": ('{"op":"search","query":"Nat add","top_k":3}', "lemma, claim (proof bodies; public checks the lemma)"),
    "phys": ('{"op":"kitaev_chain","mu":1}', "mu (number)"),
    "mlff": ('{"op":"nve_verlet_audit","coeffs":[3,0,1,0]}', "coeffs (four numbers)"),
    "scholar": ('{"op":"voi_correlated_sources"}', "evidence_ids, ci_low, ci_high, tau_hat"),
}
FIELDS = {
    "lean": {"lemma", "claim"},
    "phys": {"mu", "t", "delta"},
    "mlff": {"coeffs", "nonconservative_leak"},
    "scholar": {"evidence_ids", "ci_low", "ci_high", "tau_hat"},
}
OPTIONAL = {"phys": {"t", "delta"}, "mlff": {"nonconservative_leak"}}


def _json(value) -> str:
    return json.dumps(value, sort_keys=True, allow_nan=False, ensure_ascii=False, separators=(",", ":"))


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _read(path: Path, digest: str) -> bytes:
    if path.is_symlink() or not path.is_file():
        raise ValueError(f"Expected a regular file for {path.name}.")
    with path.open("rb") as stream:
        raw = stream.read(1_048_577)
    if len(raw) > 1_048_576 or _sha(raw) != digest:
        raise ValueError(f"SHA-256 mismatch for {path.name}.")
    return raw


def _problem(row: dict) -> str:
    prompt = row["prompt"]
    if _sha(prompt.encode()) != row["prompt_sha256"]:
        raise ValueError("Prompt digest mismatch.")
    # Attachment keys are sorted inside the public data dictionary.
    parts = [prompt]
    attachments = row["attachments"]
    for name in attachments:
        if not re.fullmatch(r"[a-zA-Z0-9_]+(?:\.json)?", name):
            raise ValueError("Invalid attachment name.")
    if attachments:
        if list(attachments) != sorted(attachments):
            raise ValueError("Problem digest mismatch.")
        parts.extend(("Public data (the dictionary data in Python)\n", _json(attachments), "\n"))
    body = "".join(parts)
    if _sha(body.encode()) != row["problem_sha256"]:
        raise ValueError("Problem digest mismatch.")
    return body


def _catalog(path: Path) -> dict:
    """Authenticate and snapshot the release. Never dereference task-supplied paths."""
    root = path.parent
    manifest = _read(root / "public.sha256", PUBLIC_SHA256)
    pins = {}
    for line in manifest.decode("ascii").splitlines():
        digest, name = line.split("  ")
        if name in pins:
            raise ValueError("Duplicate release file.")
        pins[name] = digest
    expected = {"tasks.json"} | {f"public/{a}{i}.json" for i in TASKS for a in "VS"}
    if pins.keys() != expected or (root / "public").is_symlink():
        raise ValueError("Invalid public file set.")
    data = load_object(_read(path, pins["tasks.json"]).decode())
    rows = data["tasks"]
    if len(rows) != data["count"] or len(rows) != len(TASKS):
        raise ValueError("Incomplete task catalog.")
    result = {}
    for row in rows:
        task = row["task_id"]
        if task in result or task not in TASKS or TASKS[task] != row["domain"]:
            raise ValueError("Invalid task identity.")
        body = _problem(row)
        views = {}
        for arm in "VS":
            name = f"public/{arm}{task}.json"
            meta = row["presentations"][arm]
            if meta["path"] != name or meta["sha256"] != pins[name]:
                raise ValueError("Presentation link mismatch.")
            obj = load_object(_read(root / name, pins[name]).decode())
            if (obj["id"] != task or obj["domain"] != row["discipline"]
                    or _sha(_json(obj).encode()) != meta["task_sha256"]
                    or not obj["prompt"].startswith(body + "\n")):
                raise ValueError("Presentation differs from the public problem.")
            views[arm] = obj["prompt"]
        if not views["S"].startswith(views["V"] + "\n\nOptional domain instruments. "):
            raise ValueError("Unexpected presentation difference.")
        result[task] = row, views
    return result


def _display(text: str, *, prefix: str = "| ") -> None:
    """Keep control characters in data from becoming terminal instructions."""
    for line in text.split("\n"):
        print(prefix + "".join(c if c.isprintable() else ascii(c)[1:-1] for c in line))


def _pair(raw: str) -> list:
    # Reuse the shared duplicate-key and finite-number checks for a JSON array.
    wrapper = load_object('{"pair":' + raw + '}')
    pair = wrapper["pair"]
    if (len(wrapper) != 1 or type(pair) is not list or len(pair) != 2
            or any(type(item) is not dict for item in pair)):
        raise ValueError("Expected race [OBJECT,OBJECT].")
    return pair


class _Session:
    def __init__(self, catalog: dict):
        check_sources()
        from .forward.instrument import Forward

        from .policy import Policy
        self.policy = Policy()
        self.catalog = catalog
        self.registry = InstrumentRegistry(include_user=False)
        self.registry.register(Forward())
        self.demos = load_object((HERE / "demos.json").read_text(encoding="utf-8"))
        self.task = self.demo = self.ballot = self.paper = None
        self.delivery = None
        self.lab = None

    def _review(self, submission: dict) -> str:
        spec = self.demo
        if not spec:
            raise ValueError("Select a local demo first. " + SCOPE)
        if not submission or submission.keys() - FIELDS[spec["domain"]]:
            raise ValueError("Use only the submission fields shown by demo.")
        v = self.registry.verify(submission, spec, mode="public")
        status = "UNAVAILABLE" if v.evidence_tier == "unavailable" else ("PASS" if v.public_pass else "FAIL")
        return f"public {status} [{v.evidence_tier}] {v.summary}\n{_json(v.metrics)}"

    def _race(self, arg: str) -> None:
        self.ballot = None
        pair = _pair(arg)
        order = [0, 1] if secrets.randbelow(2) == 0 else [1, 0]
        # Evaluate in display order. No participant identities or hidden scores.
        entries = []
        for label, idx in zip("AB", order):
            diagnosis = self._review(pair[idx])
            brief = _json(pair[idx])
            if len(brief) > 400:
                brief = brief[:397] + "..."
            entries.append(f"{label}  {brief}\n{diagnosis}")
        print("Blind comparison  |  demo submissions in random order")
        for entry in entries:
            _display(entry)
        self.ballot = order
        print("Public checks only. Enter vote A, vote B, vote tie or vote skip.")

    def _vote(self, arg: str) -> None:
        if self.ballot is None:
            raise ValueError("No pending race.")
        choice = arg.lower()
        if choice not in ("a", "b", "tie", "skip"):
            raise ValueError("Expected A, B, tie or skip.")
        a, b = self.ballot
        self.ballot = None
        print(f"Human vote {choice.upper()}  |  A = input {a+1}, B = input {b+1}  |  session only")

    def _examples(self, cmd: str, arg: str) -> None:
        if cmd == "tour" and arg:
            raise ValueError("Use tour without arguments.")
        if cmd == "example" and arg not in RESIDUALS:
            raise ValueError("Expected example and an instrument name.")
        guide = self.registry.probe("forward", {"op": "guide"})["examples"]
        if cmd == "tour":
            print("Instrument   Numerical check            Residual    Derivative error   Status")
        for request in guide:
            op = request["op"]
            if cmd == "example" and op != arg:
                continue
            result = self.registry.probe("forward", request)
            if cmd == "example":
                print(op + " " + _json({k: v for k, v in request.items() if k != "op"}))
                _display(_json(result))
            else:
                kind = RESIDUALS[op]
                fd = result.get("derivative_max")
                derivative = "-" if fd is None else f"{fd:.3e}"
                status = "OK" if result["consistent"] else "CHECK"
                print(f"{op:<13}{kind:<24}{result[kind]:>11.3e}{derivative:>19}   {status}")

    def command(self, cmd: str, arg: str) -> None:
        if cmd in ("tour", "example"):
            self._examples(cmd, arg)
        elif cmd == "bound":
            from .uncertainty import interactive
            result = interactive(arg)
            print(f"Guaranteed error radius {result['radius']}  |  no more probes {result['radius_now']}")
            _display(_json(result))
        elif cmd == "policy":
            _display(self.policy.command(arg))
        elif cmd == "design":
            from .observability import interactive
            _display(interactive(arg))
        elif cmd == "plan":
            from .planner import interactive
            result = interactive(arg)
            risk = result["numerator"] / result["denominator"]
            if result["next"]:
                print(f"Expected loss {risk:.12g}  |  next settings {result['next']}")
            else:
                print(f"Expected loss {risk:.12g}  |  choose decision {result['decision']}")
            _display(_json(result))
        elif cmd in RESIDUALS:
            data = load_object(arg)
            if "op" in data:
                raise ValueError("The command already specifies the operation.")
            _display(_json(self.registry.probe("forward", dict(data, op=cmd))))
        elif cmd == "probe" and arg.partition(" ")[0] == "forward":
            data = load_object(arg.partition(" ")[2])
            _display(_json(self.registry.probe("forward", data)))
        elif cmd == "help":
            print(HELP)
        elif cmd == "lab":
            from .labs import LabSession, MENU
            if not arg:
                print(MENU)
                return
            if arg.startswith("proof "):
                fresh = LabSession("proof", proof_task=arg[6:].strip())
            else:
                fresh = LabSession(arg)
            self.task = self.demo = self.ballot = self.paper = self.delivery = None
            self.lab = fresh
            print(f"Public lab {arg}  |  guide for example inputs, status for readings")
            self._describe_lab()
        elif self.lab and cmd in ("guide","status","acquire","probe","check","submit",
                                   "submit_verified","receipt","replay"):
            if cmd == "guide" and not arg:
                print("Example for a fresh session. The first line restarts the lab.")
                if self.lab.name == "rig":
                    print("Use this example's readings to check the order. Simulation and submission require C99.")
                elif self.lab.name == "proof" and self.lab.experiment.task_id.startswith("MX"):
                    print("Both skip tactics deliberately leave goals open. Replace them with your proofs.")
                _display("\n".join(self.lab.guide()), prefix="")
            elif cmd == "status" and not arg:
                self._describe_lab()
            else:
                result = self.lab.perform(cmd, arg)
                if cmd == "check":
                    print("Public lab check", "PASS" if result.get("pass") is True else "NOT PASSED")
                elif cmd in ("submit", "submit_verified"):
                    print("Public lab claim verified and closed. Use replay to repeat.")
                _display(_json(result))
        elif cmd == "paper":
            fresh = reader.Session(margin=float(arg) if arg else None)
            self.lab = None
            self.delivery = None
            self.task = self.demo = self.ballot = None
            self.paper = fresh
            reader.show_catalog(fresh)
            reader.show_status(fresh)
        elif cmd in ("read", "replay"):
            if not self.paper:
                raise ValueError("Begin with paper or paper MARGIN.")
            if cmd == "read":
                reader.step(self.paper, arg)
            else:
                if arg:
                    raise ValueError("Use replay without arguments.")
                receipt = self.paper.receipt()
                copy = reader.Session(margin=self.paper.margins)
                copy.verify(reader.encode(receipt))
                print("Reading history verified", receipt["trace"])
                reader.show_status(copy)
        elif cmd == "list":
            if not self.catalog:
                raise ValueError("Supply --tasks /path/to/tasks.json with its complete public release.")
            print(f"{len(self.catalog)} verified tasks  |  domain  |  observation budget")
            for i, (row, _) in self.catalog.items():
                print(f"{i}  {row['domain']:<8}  {row['budget']}")
        elif cmd == "open":
            # A context change cancels a ballot, even if the new ID is invalid.
            self.ballot = None
            if arg not in self.catalog:
                raise ValueError("Unknown task. Use list to see available IDs.")
            self.lab = self.delivery = self.demo = self.paper = None
            self.task = arg
            row, _ = self.catalog[arg]
            print(f"{arg}  |  {row['domain']}  |  observation budget {row['budget']}")
            _display(row["prompt"])
            print("Attachments: " + (", ".join(row["attachments"]) or "none"))
            print(SCOPE)
        elif cmd in ("data", "view"):
            if not self.task:
                raise ValueError("Select a task with open ID first.")
            row, views = self.catalog[self.task]
            if cmd == "data":
                if arg not in row["attachments"]:
                    raise ValueError("Unknown attachment for this task.")
                _display(_json(row["attachments"][arg]))
            else:
                if arg not in ("S", "V", "diff"):
                    raise ValueError("Use view V, view S or view diff.")
                print("Archived evaluator instructions. " + SCOPE)
                _display(views["S"][len(views["V"])+2:] if arg == "diff" else views[arg])
        elif cmd == "demo":
            self.ballot = None
            if arg not in DOMAINS:
                raise ValueError("Choose demo lean, phys, mlff or scholar.")
            demo = strip_private_spec(self.demos[arg])
            optional = OPTIONAL.get(arg, set())
            delivery = Delivery(demo["task_id"], FIELDS[arg] - optional, optional=optional)
            self.lab = self.task = self.paper = None
            self.demo, self.delivery = demo, delivery
            example, fields = EXAMPLES[arg]
            print(f"{self.demo['task_id']}  |  {self.demo['title']}")
            _display(_json(self.demo["public_config"]))
            print(f"probe {example}\ncheck fields: {fields}")
        elif cmd == "probe":
            domain = self.demo["domain"] if self.demo else TASKS.get(self.task)
            if not arg.startswith("{"):
                domain, _, arg = arg.partition(" ")
            if domain not in DOMAINS:
                raise ValueError("Use probe DOMAIN OBJECT or select a task or demo first.")
            request = load_object(arg)
            if domain == "lean" and ("goals" in request or request.get("op") == "goals"):
                selected = self.demo["task_id"] if self.demo else self.task
                if selected:
                    tpl_id = LEAN_TEMPLATES.get(selected)
                    if tpl_id is None:
                        raise ValueError("Select a bundled Lean lab statement before checking Lean goals.")
                    if request.get("task_id", tpl_id) not in (selected, tpl_id):
                        raise ValueError("The proof must match the selected task.")
                    # The adapter cross-checks aliases, public_config and template bytes.
                    request["task_id"] = tpl_id
            _display(_json(self.registry.probe(domain, request)))
        elif cmd == "check":
            _display(self._review(load_object(arg)))
        elif cmd in ("submit", "receipt"):
            if not self.delivery:
                raise ValueError("Select a local demo first. " + SCOPE)
            if cmd == "submit":
                saved = self.delivery.write("result.json", arg.encode("utf-8"))
                print("Saved in memory. Receipt only, no verdict.")
            else:
                if arg:
                    raise ValueError("Use receipt without arguments.")
                saved = self.delivery.saved
                if saved is None:
                    raise ValueError("No answer saved for this demo.")
                _display(saved.raw.decode("utf-8"))
            _display(_json(saved.receipt()))
        elif cmd == "race":
            self._race(arg)
        elif cmd == "vote":
            self._vote(arg)
        else:
            raise ValueError("Unknown command. Use help for public operations.")

    def _describe_lab(self):
        state = self.lab.status()
        print(f"State: {state['state']}  |  claim fields: {', '.join(state['fields'])}")
        for key, value in state["instructions"].items():
            if key != "fields":
                _display(key + "  " + (value if isinstance(value,str) else _json(value)))
        for reading in state["readings"]:
            _display("observed  " + _json(reading))
        for key in state.get("verified_sha256", []):
            _display("submit_verified " + key)


_ERRORS = (ValueError, TypeError, LookupError, ArithmeticError, OSError, RuntimeError,
           AttributeError, subprocess.SubprocessError)


def run(args) -> int:
    """Run an interactive session or replay a pipe of one-line public requests."""
    interactive = sys.stdin.isatty()
    try:
        path = Path(args.tasks) if args.tasks else DEFAULT_TASKS
        # Wheels can still run the four demos without the separate public corpus.
        session = _Session(_catalog(path) if args.tasks or path.exists() else {})
    except _ERRORS as exc:
        _display(f"Startup error: {exc}")
        return 2
    print("RockyScience  |  public terminal  |  start with lab rig, then guide")
    print("Type lab for six experiments, tour for eight instruments, or help for all commands.")
    print(SCOPE)
    failed = False
    while True:
        try:
            if interactive:
                label = "paper" if session.paper else session.task or (session.demo or {}).get("domain", "home")
                if session.lab:
                    label = session.lab.name
                print(f"rockyscience[{label}]> ", end="")
            # A pipe client can wait for both diagnostics before sending a vote.
            sys.stdout.flush()
            line = sys.stdin.readline(LIMIT + 1)
            if not line:
                break
            if len(line) > LIMIT:
                while line and not line.endswith("\n"):
                    line = sys.stdin.readline(LIMIT + 1)
                raise ValueError("Command too long.")
            words = line.strip().split(maxsplit=1)
            if not words:
                continue
            if words[0] in ("quit", "exit"):
                break
            arg = words[1] if len(words) > 1 else ""
            if session.lab and session.lab.name == "proof" and words[0] in ("check", "submit"):
                # One delimiter belongs to the command. All other JSON whitespace
                # except the line terminator is part of the checked proof file.
                payload = line.lstrip().removesuffix("\n").removesuffix("\r")[len(words[0]):]
                if payload and payload[0] not in " \t":
                    raise ValueError("Separate the proof command and JSON with a space or tab.")
                arg = payload[1:]
            session.command(words[0], arg)
        except BrokenPipeError:
            return 1
        except KeyboardInterrupt:
            print()
            return 130
        except _ERRORS as exc:
            _display(f"Error: {exc}")
            failed = True
    return int(failed and not interactive)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tasks")
    raise SystemExit(run(parser.parse_args()))
