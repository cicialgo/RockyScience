"""Synthesize from the public spin law. Validate by explicit replay in all 924 worlds."""
from functools import lru_cache

from .model import BUDGET, PAIRS, SCANS, reading, require, scan_id, words

NODES = (3**BUDGET-1)//2
FAULTS = (None,) + tuple((d, s) for d in SCANS for s in (1, 2))


@lru_cache(maxsize=1)
def design():
    """Compute a robust tree from scratch, with no access to a selected specimen."""
    table = words()
    masks = [[sum(1 << i for i, word in enumerate(table) if word[d] == b)
              for b in range(3)] for d in SCANS]

    @lru_cache(None)
    def search(clean, spent, unused, left):
        if (clean | spent).bit_count() <= 1:
            return ()
        # A clean candidate needs space for its nominal suffix and two
        # substitutions at each remaining step. A spent candidate needs one.
        if (1+2*left)*clean.bit_count() + spent.bit_count() > 3**left:
            return None
        options = []
        for d in SCANS:
            if not (unused >> d) & 1:
                continue
            children = []
            for b, mask in enumerate(masks[d]):
                fresh = clean & mask
                used = (spent & mask) | (clean & ~mask)
                need = (2*left-1)*fresh.bit_count() + used.bit_count()
                children.append((need, b, fresh, used))
            children.sort(reverse=True)
            if children[0][0] <= 3**(left-1):
                options.append((tuple(c[0] for c in children), d, children))
        for _, d, children in sorted(options):
            branches = [None]*3
            for _, b, fresh, used in children:
                branches[b] = search(fresh, used, unused ^ (1 << d), left-1)
                if branches[b] is None:
                    break
            else:
                return d, tuple(branches)
        return None

    tree = search((1 << len(table))-1, 0, (1 << len(SCANS))-1, BUDGET)
    search.cache_clear()
    require(tree is not None, "No robust policy found.")
    text = ["."] * NODES

    def pack(node, subtree):
        if subtree:
            d, children = subtree
            text[node] = format(d, "x")
            for b, child in enumerate(children):
                pack(3*node+1+b, child)
    pack(0, tree)
    return "".join(text)


def decode(policy):
    if type(policy) is list:
        require(1 <= len(policy) <= 16, "A fixed sequence has 1 to 16 scan IDs.")
        sequence = tuple(map(scan_id, policy))
        require(len(set(sequence)) == len(sequence), "Do not repeat a scan.")
        return sequence
    if policy == "auto":
        return design()
    require(type(policy) is str and len(policy) == NODES and
            all(ch in ".0123456789abcdef" for ch in policy),
            "Use auto, a fixed list of scan IDs or a 364-character policy.")
    return policy


def _next(code, node, depth):
    if type(code) is tuple:
        return None if depth == len(code) else code[depth]
    if node >= NODES or code[node] == ".":
        return None
    return int(code[node], 16)


def follow(code, trace):
    """Check exact path compliance, even when a different order gives the same data."""
    node = 0
    for depth, (scan, digit) in enumerate(trace):
        require(scan == _next(code, node, depth), "The observations diverge from the policy.")
        node = 3*node+1+digit
    d = _next(code, node, len(trace))
    require(d is None or all(j != d for j, _ in trace), "Policy repeats a scan.")
    return d


def walk(code, index, fault):
    node, trace, mask = 0, [], 0
    while True:
        d = _next(code, node, len(trace))
        if d is None:
            return tuple(trace)
        require(not (mask >> d) & 1, "Policy repeats a scan on a reachable branch.")
        mask |= 1 << d
        b = reading(index, fault, d)
        trace.append((d, b))
        node = 3*node+1+b


def verify(policy):
    """Check the policy for every pair, with no fault and each single-channel error."""
    code = decode(policy)
    leaves = {}
    counts = {}
    for i in range(len(PAIRS)):
        for fault in FAULTS:
            trace = walk(code, i, fault)
            counts[len(trace)] = counts.get(len(trace), 0)+1
            leaves.setdefault(trace, {}).setdefault(i, fault)
    ambiguous = [(trace, states) for trace, states in leaves.items() if len(states) > 1]
    robust = not ambiguous
    report = dict(robust=robust, within_budget=max(counts) <= BUDGET,
                  worlds=sum(counts.values()), stopping_counts=dict(sorted(counts.items())),
                  leaves=len(leaves), ambiguous_leaves=len(ambiguous))
    if ambiguous:
        trace, states = ambiguous[0]
        report["collision"] = {
            "trace": [list(row) for row in trace],
            "worlds": [{"pair": list(PAIRS[i]), "fault": list(f) if f else None}
                       for i, f in list(states.items())[:2]],
        }
    return report
