"""Plan a defocused exposure series without reading a specimen or spending a measurement."""
from itertools import combinations
from math import comb
from .camera import CORNERS

def _survives(offsets):
    if len(offsets)!=6 or not set(CORNERS)<=set(offsets):
        return False
    parity={(r%2,c%2) for r,c in (divmod(d,3) for d in offsets)}
    return len(parity)>=3

SUPPORTS=tuple(frozenset(g) for g in combinations(range(9),6) if _survives(g))

def preview(exposures):
    """Count fully identifying completions at generic parameters in the unrounded model."""
    if type(exposures)!=list or len(exposures)>6:
        raise ValueError("Use up to six [row,column,plane] settings.")
    used=set()
    for e in exposures:
        if (type(e)!=list or len(e)!=3 or any(type(n) is not int for n in e)
            or not 0<=e[0]<=2 or not 0<=e[1]<=2 or not -3<=e[2]<=3 or tuple(e) in used):
            raise ValueError("Use distinct integer settings. Row and column run from 0 to 2 and plane from -3 to 3.")
        used.add(tuple(e))
    slots=6-len(used)
    offsets={3*r+c for r,c,_ in used}
    compatible=sum(offsets<=s for s in SUPPORTS) if len(offsets)==len(used) else 0
    count=compatible*7**slots
    remaining=comb(63-len(used),slots)
    if not count:
        if len(offsets)<len(used):
            why="Several planes share a position. Six exposures now cover at most five different positions."
        elif len(set(CORNERS)-offsets)>slots:
            why="The remaining budget cannot cover all specimen corners."
        else:
            why="All completions leave a periodic ambiguity or miss a specimen corner."
    elif not slots:
        why="This design has generic local rank 101. Numerical conditioning still matters."
    else:
        why="Some completions can reach local rank 101. Check a candidate before making another exposure."
    return dict(remaining_exposures=slots,distinct_positions=len(offsets),possible_sets=remaining,
                generic_full_rank_sets=count,still_possible=bool(count),explanation=why,
                scope="Hypothetical design only. Generic local rank for unrounded intensities does not certify reconstruction.")
