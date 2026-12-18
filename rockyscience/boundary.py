"""One-way verification boundary separating public readiness checks from held-out evaluation."""
from __future__ import annotations
import json
import math
from pathlib import Path
from typing import Any

PUBLIC_TASK_KEYS = ("task_id", "id", "title", "domain", "prompt", "budget", "attachments", "template")
_RESERVED = frozenset({
    "held_out", "heldout", "private", "secret", "gold", "oracle", "ground_truth",
    "private_truth", "solution", "reference_solution", "control_solution", "answer_key",
    "true_tau", "true_coeffs", "true_labels", "private_check", "grader",
})


def validate_mode(mode: str) -> None:
    if type(mode) is not str or mode not in ("public", "held_out"):
        raise ValueError(f"Unknown verification mode: {mode!r}")


def _public_value(value: Any) -> Any:
    if isinstance(value, dict):
        result = {}
        for key, child in value.items():
            if type(key) is not str:
                raise ValueError("Task keys must be strings.")
            field = key.strip().casefold().replace("-", "_").lstrip("_")
            if field not in _RESERVED and not field.startswith(("private_", "held_out_", "secret_")):
                result[key] = _public_value(child)
        return result
    if isinstance(value, (list, tuple)):
        return [_public_value(item) for item in value]
    if value is None or type(value) in (int, str, bool) or (type(value) is float and math.isfinite(value)):
        return value
    raise ValueError("Expected finite JSON data in the public task.")


def load_object(raw: str) -> dict[str, Any]:
    """Reject ambiguous duplicate fields and non-finite values at the JSON boundary."""
    def pairs(items: list) -> dict:
        values = dict(items)
        if len(items) != len(values):
            raise ValueError("Duplicate JSON field.")
        return values

    obj = json.loads(raw, object_pairs_hook=pairs)
    if not isinstance(obj, dict):
        raise ValueError("Expected a JSON object.")
    json.dumps(obj, allow_nan=False)
    return obj


def resolve_within(root: Path, relative: str | Path) -> Path:
    """Resolve a path strictly inside `root` without escaping parent directories."""
    base = root.resolve()
    candidate = Path(relative)
    if candidate.is_absolute():
        candidate = candidate.relative_to(base)
    if not candidate.parts or ".." in candidate.parts:
        raise ValueError(f"Path outside workspace root: {relative}")
    target = (base / candidate).resolve()
    if target != base and base not in target.parents:
        raise ValueError(f"Symlink escape outside workspace root: {relative}")
    return target


def strip_private_spec(spec: dict[str, Any]) -> dict[str, Any]:
    """Copy the allowlisted public view. Task authors must audit its content too."""
    out = {k: _public_value(spec[k]) for k in PUBLIC_TASK_KEYS if k in spec}
    cfg = spec.get("public_config", {})
    if not isinstance(cfg, dict):
        raise ValueError("public_config must be a JSON object.")
    out["public_config"] = _public_value(cfg)
    return out


def validate_verdict(v: Any) -> None:
    """Enforce monotonic invariants between public checks and held-out strong passes."""
    validate_mode(v.mode)
    if type(v.public_pass) is not bool or type(v.strong_pass) is not bool:
        raise ValueError("Pass flags must be booleans.")
    if v.mode == "public" and v.strong_pass:
        raise ValueError("Public checks cannot grant a strong pass.")
    if v.strong_pass and not v.public_pass:
        raise ValueError("A submission cannot pass held-out grading while failing public checks.")
    if v.strong_pass and v.evidence_tier not in ("live_toolchain", "bound_receipt"):
        raise ValueError("Strong verification requires live toolchain or receipt-bound execution.")
    if not isinstance(v.metrics, dict):
        raise ValueError("Metrics must be a JSON object.")
    json.dumps(v.metrics, allow_nan=False)
