"""Local proof checks on fixed statements. No benchmark grading is involved."""
from __future__ import annotations

from .packs.math_lean import instrument as lean
from .packs.math_lean import lean_core as core


TASK = "DEMO-LEAN-01"


def _unavailable() -> dict:
    return {"status": "unavailable", "feedback": lean.UNAVAILABLE}


class ProofLab:
    """Compare an auxiliary proof with the complete public theorem."""

    fields = frozenset({"lemma", "claim"})

    def __init__(self, task_id: str = TASK):
        if type(task_id) is not str or task_id not in lean.TEMPLATES:
            raise ValueError("Choose lab proof or lab proof MX01 through MX06.")
        self._task_id = task_id

    @property
    def task_id(self):
        return self._task_id

    def describe(self) -> dict:
        try:
            _, template = lean._statement({"task_id": self.task_id})
        except lean.TOOL_ERRORS:
            return _unavailable()
        return {
            "task_id": self.task_id,
            "template_sha256": core.sha(template),
            "budget": 0,
            "statement": template.decode(),
            "fields": sorted(self.fields),
            "instructions": ("Give tactic bodies without the outer 'by'. Check verifies both theorems and audits "
                             "their axioms. Use submit_verified SHA256 to recheck a saved proof or submit JSON "
                             "to submit directly. Maximum 64000 UTF-8 bytes per answer."),
            "probes": ([{"search": "Nat.add_right_comm"}, {"lemma": "simp"},
                        {"goals": {"lemma": "simp", "claim": "rw [aux a, aux b]"}}] if self.task_id == TASK
                       else [{"search": "Nat"}, {"lemma": "skip"},
                             {"goals": {"lemma": "skip", "claim": "skip"}}]),
            "runtime": "Signature search works offline. Live proofs require pinned Lean 4.32.0 and the macOS sandbox.",
        }

    def acquire(self, req: dict) -> dict:
        raise ValueError("Proofs have no metered observations. Use probe to inspect signatures or goals.")

    def probe(self, req: dict) -> dict:
        if type(req) is not dict or len(req) != 1:
            raise ValueError("Provide exactly one of search, lemma or goals.")
        if "goals" in req:
            return self._goals(req["goals"])
        try:
            adapter = lean.LeanInstrumentAdapter()
            if "search" in req:
                return adapter.probe({"search": req["search"]})
            if "lemma" in req:
                # The pack checks the pair's syntax but compiles only aux in public mode.
                partial = adapter.verify({"lemma": req["lemma"], "claim": "skip"},
                                         {"task_id": self.task_id}, mode="public")
                if partial.evidence_tier == "unavailable":
                    return _unavailable()
                stage = partial.metrics.get("public", {})
                return {
                    "scope": "lemma only",
                    "claim_checked": False,
                    "task_id": self.task_id,
                    "template_sha256": lean.TEMPLATES[self.task_id],
                    "status": "lemma_verified" if partial.public_pass else stage.get("status", "invalid"),
                    "feedback": partial.summary,
                    "details": stage,
                    "compiled": partial.metrics.get("public_sha256"),
                }
        except lean.TOOL_ERRORS:
            return _unavailable()
        raise ValueError("Provide exactly one of search, lemma or goals.")

    def _goals(self, pair: dict, *, raw: bytes | None = None) -> dict:
        # Use only the public full compiler. Never forward task IDs or source templates.
        if type(pair) is not dict or pair.keys() != self.fields or any(type(v) is not str for v in pair.values()):
            raise ValueError("Expected exactly two tactic strings, lemma and claim.")
        try:
            # Bind the compiler's independently rendered source to the original envelope.
            # Reserializing first could hide oversized files or ambiguous input.
            _, template = lean._statement({"task_id": self.task_id})
            source = core.source_for(template, lean._answer(pair) if raw is None else raw, True)
            result = lean.LeanInstrumentAdapter().probe({"task_id": self.task_id, "goals": pair})
            if result.get("status") != "verified":
                return result
            details = result.get("details")
            audits = details.get("axioms") if type(details) is dict else None
            if (result.get("task_id") != self.task_id
                    or result.get("template_sha256") != core.sha(template)
                    or result.get("compiled") != core.sha(source.encode())
                    or type(audits) is not dict or audits.keys() != {"aux", "claim"}
                    or any(type(deps) is not list or any(type(d) is not str or d not in core.ALLOWED_AXIOMS
                                                         for d in deps) for deps in audits.values())):
                return _unavailable()
            return result
        except lean.TOOL_ERRORS:
            return _unavailable()
        except lean.INVALID as exc:
            return {"status": "invalid", "feedback": str(exc)[:240]}

    def check(self, answer: dict, *, raw: bytes | None = None) -> dict:
        report = self._goals(answer, raw=raw)
        return {**report, "pass": report.get("status") == "verified"}
