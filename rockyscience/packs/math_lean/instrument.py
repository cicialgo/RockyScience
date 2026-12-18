"""Lean 4.32.0 checks for the frozen public SciMix-24 templates and the demo.

Only the packaged statements and pinned Darwin runtime are accepted. Discovery
does not invoke elan, user-configured binaries or any package manager.
"""
from __future__ import annotations

import json
from pathlib import Path
import re
import subprocess
from typing import Any, Sequence

from rockyscience.boundary import validate_mode
from rockyscience.packs.math_lean import lean_core as core
from rockyscience.protocol import InstrumentProbe, VerificationVerdict, make_verdict

HERE = Path(__file__).resolve().parent
TEMPLATES = {
    "DEMO-LEAN-01": "9e10c6f0075af7279bc5555d1949bd1d5e05ae49bffb9d9257b01200fc0a9b19",
    "MX01": "02d6222d98baa9d9f521973e9c9ba8a66911cb72f203e9de6bc7530a5ec76e62",
    "MX02": "88b5d04b9a1bb4346b3e7ff07ebc551aff9abd55acbcf3816000a8aa8a9e4625",
    "MX03": "38610d3f101a697cd94438c8873d2e4cfd37106d66621bb93208360de380c1c0",
    "MX04": "5394b82ff5d1ca52c694536bff6f0f1e889865a9752223eda0c1699039b8fe27",
    "MX05": "32e3dd95166e0623ad50b66dc57615939b9e63b522e9e321dc0e9aa26c36c268",
    "MX06": "1aec405aa2745da3eee2601e843d610fe77beaed3500ebd352eed5dd69b0206d",
}
INDEX_SHA = "7c70adeba660310e72d1ea15a4c6b348aee3b38e063ef10d7ac7f6fd01a52b95"
UNAVAILABLE = "Lean check unavailable. A pinned Lean 4.32.0 runtime, Init, macOS sandbox and complete diagnostics are required."
TOOL_ERRORS = (core.InfraError, core.ToolError, OSError, subprocess.SubprocessError, KeyError)
INVALID = (ValueError, TypeError, RecursionError, OverflowError)


def _statement(spec: dict) -> tuple[str, bytes]:
    """A supplied template is only a lookup key. Never compile caller-supplied statements."""
    cfg = spec.get("public_config", {})
    if type(cfg) is not dict:
        raise ValueError("Expected public_config to be an object.")
    keys = [d[k] for d in (spec, cfg) for k in ("task_id", "id") if k in d]
    texts = [d["template"] for d in (spec, cfg) if "template" in d]
    if not keys and texts and type(texts[0]) is str:
        digest = core.sha(texts[0].encode())
        keys = [name for name, pin in TEMPLATES.items() if pin == digest]
    if not keys or any(type(k) is not str or k != keys[0] or k not in TEMPLATES for k in keys):
        raise ValueError("Expected a fixed Lean task_id (MX01..MX06 or DEMO-LEAN-01).")
    task = keys[0]
    raw = core.pinned(HERE / (task + ".lean"), TEMPLATES[task])
    if any(type(t) is not str or t.encode() != raw for t in texts):
        raise ValueError("Supplied statement does not match the pinned task.")
    return task, raw


def _answer(pair: dict) -> bytes:
    if type(pair) is not dict or set(pair) != {"lemma", "claim"}:
        raise ValueError("Expected only lemma and claim.")
    return json.dumps(pair, ensure_ascii=False, allow_nan=False, sort_keys=True).encode()


def _compile(source: str, full: bool) -> tuple[str, str, dict]:
    with core.LOCK:
        code, log = core._run(source)
    return core.diagnostics(code, log, source, full)


class LeanInstrumentAdapter:
    domain = "lean"

    def __init__(self) -> None:
        data = json.loads(core.pinned(HERE / "theorems.json", INDEX_SHA))
        self._index = {row["name"]: row["signature"] for row in data}

    def status(self, workspace: Path) -> InstrumentProbe:
        caps = ("signature_search", "syntax_preflight")
        try:
            for task in TEMPLATES:
                _statement({"task_id": task})
            status, _, _ = _compile("theorem aux : True := by\n  trivial\n#print axioms aux\n", False)
            core.require(status == "verified")
        except TOOL_ERRORS + INVALID:
            return InstrumentProbe(self.domain, False, caps, UNAVAILABLE)
        return InstrumentProbe(
            self.domain, True, caps + ("lean4_kernel", "axiom_audit", "goals"),
            f"Sandboxed Lean 4.32.0 with {len(self._index)} indexed Init signatures.",
        )

    def probe(self, request: dict[str, Any], history: Sequence[dict[str, Any]] = ()) -> dict[str, Any]:
        if set(request) == {"search"}:
            fragment = request["search"]
            if type(fragment) is not str or not 1 <= len(fragment) <= 80:
                raise ValueError("Search accepts a 1–80 character name fragment.")
            s = fragment.lower()
            names = sorted((n for n in self._index if s in n.lower()), key=lambda n: (n.lower() != s, len(n), n))
            return {"total": len(names), "signatures": [self._index[n] for n in names[:5]]}

        op = request.get("op", "goals" if "goals" in request else "search")
        if op == "search":
            query = str(request.get("query") or "").lower().strip()
            top_k = max(1, min(int(request.get("top_k") or 8), 25))
            tokens = [t for t in re.split(r"[^a-z0-9']+", query) if t]
            scored = []
            for name, signature in self._index.items():
                score = sum(3 * (t in name.lower()) + (t in signature.lower()) for t in tokens)
                if score or not tokens:
                    scored.append((score, {"name": name, "signature": signature}))
            scored.sort(key=lambda item: (-item[0], item[1]["name"]))
            return {"op": "search", "query": query, "matches": [m for _, m in scored[:top_k]]}
        if op == "preflight":
            try:
                for key in ("lemma", "claim"):
                    core.validate(request.get(key), "")
                return {"op": op, "valid_syntax": True, "message": "Policy only. Lean has not checked either proof."}
            except INVALID as exc:
                return {"op": op, "valid_syntax": False, "message": str(exc)[:240]}
        if op == "goals":
            # Like the experiment's public compiler, return proof diagnostics, never a grade.
            try:
                task, template = _statement(request)
                source = core.source_for(template, _answer(request.get("goals")), True)
                status, msg, details = _compile(source, True)
            except TOOL_ERRORS:
                return {"status": "unavailable", "feedback": UNAVAILABLE}
            except INVALID as exc:
                return {"status": "invalid", "feedback": str(exc)[:240]}
            hints = sorted(set(re.findall(r"\b(?:Nat|Int|List|Fin|Bool|Eq)\.\w+", msg)) & self._index.keys())[:5]
            return {"status": status, "feedback": msg, "details": details, "compiled": core.sha(source.encode()),
                    "task_id": task, "template_sha256": TEMPLATES[task],
                    "scope": "lemma and claim", "signature_hints": [self._index[h] for h in hints]}
        raise ValueError(f"Unsupported lean probe operation: {op!r}")

    def verify(self, submission: dict[str, Any], spec: dict[str, Any], *, mode: str = "public") -> VerificationVerdict:
        validate_mode(mode)
        metrics: dict[str, Any] = {}
        public_ok = False
        try:
            task, statement = _statement(spec)
            body = _answer(submission)
            metrics.update(task_id=task, template_sha256=core.sha(statement), answer_sha256=core.sha(body))
            for full in ((False, True) if mode == "held_out" else (False,)):
                source = core.source_for(statement, body, full)
                stage = "full" if full else "public"
                metrics[stage + "_sha256"] = core.sha(source.encode())
                status, msg, evidence = _compile(source, full)
                metrics[stage] = {"status": status, **evidence}
                if status != "verified":
                    return make_verdict(domain=self.domain, mode=mode, public_pass=public_ok,
                                        metrics=metrics, summary=msg, evidence_tier="live_toolchain")
                public_ok = True
        except TOOL_ERRORS:
            # An inconclusive check is never evidence against the proof.
            return make_verdict(domain=self.domain, mode=mode, public_pass=False,
                                metrics=metrics, summary=UNAVAILABLE, evidence_tier="unavailable")
        except INVALID as exc:
            reason = str(exc)[:240]
            metrics["policy_error"] = reason
            return make_verdict(domain=self.domain, mode=mode, public_pass=public_ok, metrics=metrics,
                                summary=reason, evidence_tier="live_toolchain" if public_ok else "analytic_check")
        return make_verdict(domain=self.domain, mode=mode, public_pass=True, strong_pass=mode == "held_out",
                            metrics=metrics, summary=msg, evidence_tier="live_toolchain")
