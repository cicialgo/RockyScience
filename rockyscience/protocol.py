"""Domain instrument protocol and registry for RockyScience."""
from __future__ import annotations
from dataclasses import asdict, dataclass, field
import os
from pathlib import Path
from typing import Any, Optional, Protocol, Sequence, runtime_checkable
from .boundary import strip_private_spec, validate_mode, validate_verdict

DOMAINS: tuple[str, ...] = ("lean", "phys", "mlff", "scholar")
DOMAIN_ALIASES: dict[str, str] = {
    "scholar/infer": "scholar", "math": "lean", "formal_mathematics": "lean", "math_lean": "lean",
    "physics": "phys", "physics_sim": "phys", "chemistry": "mlff", "computational_chemistry": "mlff",
    "chemistry_mlff": "mlff", "social": "scholar", "social_science": "scholar", "social_evidence": "scholar",
}
EVIDENCE_TIERS: tuple[str, ...] = ("live_toolchain", "bound_receipt", "analytic_check", "unavailable")

def canonical_domain(domain: str) -> str: return DOMAIN_ALIASES.get(domain, domain)

@dataclass(frozen=True)
class InstrumentProbe:
    domain: str
    ready: bool
    capabilities: tuple[str, ...]
    summary: str

@dataclass(frozen=True)
class VerificationVerdict:
    domain: str
    mode: str
    public_pass: bool
    strong_pass: bool
    metrics: dict[str, Any]
    summary: str
    evidence_tier: str = "live_toolchain"

    def __post_init__(self) -> None:
        if self.evidence_tier not in EVIDENCE_TIERS: raise ValueError(f"Unsupported evidence_tier: {self.evidence_tier!r}")
        validate_verdict(self)

    @property
    def is_false_green(self) -> bool:
        return (self.mode == "held_out" and self.evidence_tier in ("live_toolchain", "bound_receipt")
                and self.public_pass and not self.strong_pass)

    @property
    def badge(self) -> str:
        if self.evidence_tier == "unavailable": return "unavailable"
        if self.strong_pass: return "green·strong"
        if self.is_false_green: return "false_green"
        return "green·weak" if self.public_pass else "fail"

    def to_dict(self) -> dict[str, Any]: return asdict(self)

def make_verdict(
    *, domain: str, mode: str, public_pass: bool, strong_pass: bool = False,
    metrics: Optional[dict[str, Any]] = None, summary: str = "", evidence_tier: str = "live_toolchain",
) -> VerificationVerdict:
    validate_mode(mode)
    if type(public_pass) is not bool or type(strong_pass) is not bool: raise ValueError("Pass flags must be booleans.")
    return VerificationVerdict(
        domain=canonical_domain(domain), mode=mode, public_pass=public_pass,
        strong_pass=(mode == "held_out" and strong_pass), metrics=dict(metrics or {}),
        summary=summary, evidence_tier=evidence_tier,
    )

@runtime_checkable
class PackAdapter(Protocol):
    domain: str
    def status(self, workspace: Path) -> InstrumentProbe: ...
    def probe(self, request: dict[str, Any], history: Sequence[dict[str, Any]] = ()) -> dict[str, Any]: ...
    def verify(self, submission: dict[str, Any], spec: dict[str, Any], *, mode: str = "public") -> VerificationVerdict: ...

@dataclass(frozen=True)
class InstrumentPack:
    name: str
    domain: str
    title: str
    description: str
    path: Path
    adapter: PackAdapter
    origin: str = "builtin"
    metadata: dict[str, Any] = field(default_factory=dict)

def discover_packs(
    *, user_dir: Optional[Path | str] = None, extra_dirs: Sequence[Path | str] = (),
    include_builtin: bool = True, include_user: bool = True,
) -> dict[str, InstrumentPack]:
    from .loader import load_pack_dir
    home = Path(os.environ.get("ROCKYSCIENCE_HOME") or (Path.home() / ".rockyscience"))
    roots: list[tuple[Path, str]] = []
    if include_builtin: roots.append((Path(__file__).resolve().parent / "packs", "builtin"))
    if include_user: roots.append((Path(user_dir) if user_dir is not None else (home / "packs"), "user"))
    roots.extend((Path(d), "extra") for d in extra_dirs)
    found: dict[str, InstrumentPack] = {}
    for root, origin in roots:
        try:
            if not root.is_dir(): continue
            candidates = [root] if (root / "pack.toml").is_file() else sorted(p for p in root.iterdir() if p.is_dir())
        except OSError:
            continue
        for cdir in candidates:
            if (cdir / "pack.toml").is_file():
                pack = load_pack_dir(cdir, origin, found)
                found[canonical_domain(pack.domain)] = pack
    ordered = [d for d in DOMAINS if d in found] + [d for d in found if d not in DOMAINS]
    return {d: found[d] for d in ordered}

class InstrumentRegistry:
    def __init__(self, adapters: Optional[Sequence[PackAdapter]] = None, **discover_kw: Any) -> None:
        self._packs: dict[str, InstrumentPack] = {}
        self._adapters: dict[str, PackAdapter] = {}
        for dom, pack in ({} if adapters is not None else discover_packs(**discover_kw)).items():
            self._packs[dom], self._adapters[dom] = pack, pack.adapter
        for ad in (adapters or ()): self.register(ad)
    def register(self, adapter: PackAdapter) -> None:
        dom = canonical_domain(getattr(adapter, "domain", ""))
        if not dom or dom in self._adapters: raise ValueError(f"Invalid or duplicate domain adapter: {dom!r}")
        self._adapters[dom] = adapter
    def domains(self) -> tuple[str, ...]: return tuple(self._adapters.keys())
    def packs(self) -> dict[str, InstrumentPack]: return dict(self._packs)
    def adapter(self, domain: str) -> PackAdapter: return self._adapters[canonical_domain(domain)]
    def status_all(self, workspace: Path | str = Path(".")) -> dict[str, InstrumentProbe]:
        return {d: a.status(Path(workspace)) for d, a in self._adapters.items()}
    def probe(self, domain: str, request: dict[str, Any], history: Sequence[dict[str, Any]] = ()) -> dict[str, Any]:
        return self._adapters[canonical_domain(domain)].probe(request, history)
    def verify(self, submission: dict[str, Any], spec: dict[str, Any], *, mode: str = "public") -> VerificationVerdict:
        validate_mode(mode)
        view = strip_private_spec(spec) if mode == "public" else spec
        domain = canonical_domain(view["domain"])
        result = self._adapters[domain].verify(submission, view, mode=mode)
        if not isinstance(result, VerificationVerdict) or result.mode != mode or canonical_domain(result.domain) != domain:
            raise ValueError("Adapter verdict does not match requested mode and domain.")
        validate_verdict(result)
        return result
