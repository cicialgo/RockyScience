"""Dynamic TOML loader for built-in and user-defined RockyScience Instrument Packs."""
from __future__ import annotations
import importlib.util
from pathlib import Path
import sys

try:
    import tomllib  # Python 3.11+
except ModuleNotFoundError:  # Lightweight fallback for Python 3.10 stdlib
    tomllib = None  # type: ignore

from .boundary import resolve_within
from .protocol import InstrumentPack, PackAdapter, canonical_domain


def _strip_toml_comment(raw: str) -> str:
    quote: str | None = None
    for idx, ch in enumerate(raw):
        if ch in ('"', "'") and (ch == "'" or idx == 0 or raw[idx - 1] != "\\"):
            if quote is None:
                quote = ch
            elif quote == ch:
                quote = None
        elif ch == "#" and quote is None:
            return raw[:idx].strip()
    return raw.strip()


def _parse_simple_toml(text: str) -> dict:
    if tomllib is not None:
        return tomllib.loads(text)
    out: dict = {}
    for raw in text.splitlines():
        line = _strip_toml_comment(raw)
        if not line or line.startswith("["):
            continue
        k, _, v = line.partition("=")
        k, v = k.strip(), v.strip()
        if len(v) >= 2 and v[0] == v[-1] and v[0] in ('"', "'"):
            out[k] = v[1:-1]
        elif v in ("true", "false"):
            out[k] = (v == "true")
        else:
            # Reject arrays, inline tables, numbers, bare words and multiline
            # strings instead of silently passing them through as strings.
            raise ValueError(
                f"Unsupported TOML value for {k or 'field'!r} in pack.toml. "
                "The Python 3.10 fallback parser supports only quoted strings "
                "and true/false; simplify the value or use Python 3.11+."
            )
    return out


def load_pack_dir(pack_dir: Path, origin: str, existing: dict[str, InstrumentPack]) -> InstrumentPack:
    manifest = _parse_simple_toml(resolve_within(pack_dir, "pack.toml").read_text(encoding="utf-8"))
    cfg = dict(manifest.get("pack") if isinstance(manifest.get("pack"), dict) else manifest)
    name = str(cfg.get("name") or pack_dir.name)
    domain = canonical_domain(str(cfg["domain"]))
    if not domain or domain in existing:
        raise ValueError(f"Duplicate or empty instrument pack domain: {domain!r}")

    entry_file, _, entry_attr = str(cfg.get("entrypoint") or "instrument.py").partition(":")
    mod_path = resolve_within(pack_dir, entry_file if entry_file.endswith(".py") else f"{entry_file}.py")
    mod_name = f"_rockyscience_pack_{origin}_{name}".replace("-", "_")
    spec = importlib.util.spec_from_file_location(mod_name, str(mod_path))
    if spec is None or spec.loader is None:
        raise ImportError(f"Unable to load pack module at {mod_path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[mod_name] = module
    spec.loader.exec_module(module)

    factory = getattr(module, entry_attr) if entry_attr else (getattr(module, "ADAPTER", None) or getattr(module, "build_adapter", None))
    if factory is None:
        factory = next(
            (v for v in vars(module).values()
             if isinstance(v, type) and canonical_domain(str(getattr(v, "domain", ""))) == domain),
            None,
        )
    if factory is None:
        raise ValueError(f"No PackAdapter found in {mod_path} for domain {domain!r}")
    adapter = factory() if isinstance(factory, type) or (callable(factory) and not hasattr(factory, "verify")) else factory
    if not isinstance(adapter, PackAdapter) or canonical_domain(str(getattr(adapter, "domain", ""))) != domain:
        raise ValueError(f"Adapter in {mod_path} does not implement PackAdapter for domain {domain!r}")

    return InstrumentPack(
        name=name,
        domain=domain,
        title=str(cfg.get("title") or name),
        description=str(cfg.get("description") or ""),
        path=pack_dir,
        adapter=adapter,
        origin=origin,
        metadata=cfg,
    )
