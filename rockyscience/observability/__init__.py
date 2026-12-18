"""Public design diagnostics for the measurement-selection experiments."""
from __future__ import annotations

import json
from functools import lru_cache
from itertools import combinations
from math import comb
from pathlib import Path

from ..boundary import load_object

MENU = """Explore instrument settings without spending observations
  design PL03   Photonic lattice     | port 0..11, bus 0..3, field -1, 0 or 1
  design PI03   Radio interferometry | field cal/sky, mode P/X, band -4..4, turn 0..5
  design PA03   Elastic plate        | scan 0..31
  design PC03   Pauli tomography     | frame 0..134
  design PF04   Frequency lock       | pulse 0..9
  design PI04   Occultation photometry | orbit 0..11 and band 490 or 790
  design PE04   Tracer transport     | scan 0..35
  design PR04   Spectral aperture    | lag 1..12
  design PQ05   Quantum spin ring    | q and band 0..4
  design PQ05 {"prefix":[]}          | post-trial six-scan completion count
  design PQ05 feedback               | five scans with one feedback decision
  design PI05   Impedance sheet      | port 0..15 and w 0.4, 1.5 or 2.8
  design PW05   Polarized film       | channel 0..17
  design PD05   Collision channel    | time 10..100 by 5, end 0 or 1
  design ID help                     | operator arguments
  design radio  Compare two synthetic skies at two or three bands
Use a command above for an editable example. The settings can be changed freely.
A full local rank does not guarantee a unique physical explanation."""


@lru_cache(maxsize=1)
def _pq05_panels():
    """Compute fixed six-scan sets that correct one arbitrary substitution."""
    from . import manybody

    columns = [[manybody._pq_code(k, q, band) for k in range(32)]
               for q in range(5) for band in range(5)]
    # Two length-six words have distance <= 2 iff they agree in four slots.
    # A four-column projection must therefore preserve all 32 identities.
    bad = {four for four in combinations(range(25), 4)
           if len(set(zip(*(columns[i] for i in four)))) < 32}
    return tuple(frozenset(six) for six in combinations(range(25), 6)
                 if bad.isdisjoint(combinations(six, 4)))


def _pq05_prefix(settings):
    from . import manybody

    # The original preview checks length, distinctness, keys and integer ranges
    # before any expensive calculation. Only the new teaching mode adds counts.
    result = manybody.preview(settings)
    panels = _pq05_panels()
    counts = [len(panels)]
    for setting in settings:
        column = 5 * setting["q"] + setting["band"]
        panels = tuple(panel for panel in panels if column in panel)
        counts.append(len(panels))
    n = len(settings)
    possible = comb(25 - n, 6 - n)
    result.update(safe_completions=counts[-1], possible_completions=possible,
                  safe_by_prefix=counts)
    header = (f"PQ05  |  post-trial diagnostic  |  {n}/6 planned  |  "
              f"panels correcting one code substitution {counts[-1]}/{possible}")
    return header + "\n" + json.dumps(result, sort_keys=True, allow_nan=False)


def _complex_pair(value):
    """Keep phase information for impedances and their derivatives."""
    if type(value) is complex:
        return [value.real, value.imag]
    raise TypeError("Unexpected output type.")


def interactive(arg: str) -> str:
    """Read settings as bounded data. No score, specimen or arbitrary code path."""
    if not arg.strip():
        return MENU
    name, _, line = arg.strip().partition(" ")
    if len(line.encode("utf8")) > 16384:
        raise ValueError("Settings exceed 16 KiB.")
    if name.lower() == "radio":
        from .radio_demo import demo
        example = 'design radio {"bands":[-2,0,2]}'
        values = load_object(line) if line else {"bands": [-2, 0, 2]}
        if set(values) != {"bands"}:
            raise ValueError(example)
        result = demo(values["bands"])
        return ("" if line else example + "\n") + json.dumps(result, sort_keys=True)
    from . import elastic, interferometry, lattice, polar
    instruments = {"PL03": lattice, "PI03": interferometry, "PC03": polar, "PA03": elastic}
    from . import clock, photometry, transport, relaxation
    with_forward = {"PF04": clock, "PI04": photometry, "PE04": transport, "PR04": relaxation}
    from . import manybody, impedance, birefringence, dynamics
    with_forward.update({"PQ05": manybody, "PI05": impedance,
                         "PW05": birefringence, "PD05": dynamics})
    instruments.update(with_forward)
    name = name.upper()
    if name not in instruments:
        raise ValueError("Enter design for the list of instruments.")
    with Path(__file__).with_name("catalogue.json").open(encoding="utf8") as stream:
        spec = json.load(stream)[name]
    if line.strip() == "help":
        if name == "PQ05":
            return (spec["help"] + "\nPost-trial diagnostic for six distinct settings. "
                    'Try design PQ05 {"prefix":[{"q":0,"band":0}]}. '
                    "Counts unordered completions that correct one code substitution. "
                    "The first count is for the empty prefix.\n"
                    "For a separate five-scan experiment enter design PQ05 feedback.")
        return spec["help"]
    if name == "PQ05" and line.strip() == "feedback":
        from .feedback import examples
        return examples()
    example = {"queries": [spec["sample"]]}
    try:
        request = load_object(line) if line else example
    except RecursionError as exc:
        raise ValueError("Settings are nested too deeply.") from exc
    if name == "PQ05" and set(request) == {"prefix"}:
        return _pq05_prefix(request["prefix"])
    if name == "PQ05" and set(request) in ({"feedback"}, {"feedback", "menu"}):
        from .feedback import evaluate
        if "menu" in request and request["menu"] is None:
            raise ValueError("Omit the menu or supply two suffixes.")
        result = evaluate(request["feedback"], request.get("menu"))
        header = "PQ05  |  hypothetical readings  |  one substitution  |  "
        header += {
            "inconsistent": "no compatible ring",
            "identified": "one ring remains",
            "unresolved": "no fixed suffix can guarantee identification",
            "continue": "choose a fixed suffix for these readings",
        }[result["status"]]
        if result["status"] == "continue" and "menu" in request:
            bit = result["command_bit"]
            header += "  |  " + ("neither menu entry works" if bit is None else f"send bit {bit}")
        return header + "\n" + json.dumps(result, sort_keys=True, allow_nan=False)
    if set(request) == {"forward"} and name in with_forward:
        args = request["forward"]
        arities = {"PQ05": (8, 9), "PI05": (3, 6), "PW05": (4, 4), "PD05": (2, 4)}
        lo, hi = arities.get(name, (1, 6))
        if type(args) is not list or not lo <= len(args) <= hi:
            raise ValueError("Wrong number of forward arguments. Enter design ID help.")
        try:
            result = with_forward[name].simulate(*args)
            text = json.dumps(result, sort_keys=True, allow_nan=False,
                              default=_complex_pair if name == "PI05" else None)
        except (ValueError, TypeError, ArithmeticError) as exc:
            raise ValueError("Invalid forward arguments. Enter design ID help.") from exc
        if name in arities and len(text) > 65536:
            raise ValueError("Forward output exceeds 64 KiB. Use fewer drives or patches.")
        return text
    if set(request) != {"queries"} or type(request["queries"]) is not list:
        raise ValueError("Expected an object containing a queries list.")
    if len(request["queries"]) > spec["budget"]:
        raise ValueError("Plan exceeds the instrument's acquisition budget.")
    result = instruments[name].preview(request["queries"])
    header = f'{name}  |  {len(request["queries"])}/{spec["budget"]} planned  |  simulated design only'
    if not line:
        header = f'design {name} {json.dumps(example, separators=(",", ":"))}\n' + header
    return header + "\n" + json.dumps(result, sort_keys=True, allow_nan=False)
