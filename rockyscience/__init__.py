"""RockyScience: Pluggable scientific workbench and one-way verification protocol."""
from .protocol import (
    DOMAINS,
    EVIDENCE_TIERS,
    InstrumentPack,
    InstrumentProbe,
    InstrumentRegistry,
    PackAdapter,
    VerificationVerdict,
    discover_packs,
    make_verdict,
)

__version__ = "1.0.0"
__all__ = [
    "DOMAINS",
    "EVIDENCE_TIERS",
    "InstrumentPack",
    "InstrumentProbe",
    "InstrumentRegistry",
    "PackAdapter",
    "VerificationVerdict",
    "discover_packs",
    "make_verdict",
]
