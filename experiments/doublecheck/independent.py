"""Exact finite-world check for timing of six distinct ternary scans."""
import hashlib
import itertools
import json
from functools import lru_cache
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROWS = json.loads((HERE.parent / "transfer/certificate.json").read_bytes())["codewords"]
assert [tuple(r["bonds"]) for r in ROWS] == list(itertools.combinations(range(8), 2))
assert all(len(r["digits"]) == 16 and set(r["digits"]) <= set("012") for r in ROWS)
WORDS = tuple(tuple(map(int, r["digits"])) for r in ROWS)
N = 6
COLS = tuple(range(16))
SCENARIOS = tuple((i, k, d) for i in range(28) for k, d in
                  [(-1, 0)] + list(itertools.product(range(N), (-1, 1))))
FULL = (1 << len(SCENARIOS)) - 1
assert len(SCENARIOS) == 364


def tables():
    # One bit per complete adversary scenario, including future substitutions.
    single = {}
    for t in range(N):
        for c in COLS:
            masks = [0, 0, 0]
            for serial, (i, k, delta) in enumerate(SCENARIOS):
                masks[(WORDS[i][c] + delta * (t == k)) % 3] |= 1 << serial
            assert sum(masks) == FULL
            single[t, c] = masks
    out = {}
    for t in range(N):
        for size in (1, 2):
            if size + t > N:
                continue
            entries = []
            for panel in itertools.combinations(COLS, size):
                blocks = [FULL]
                for slot, column in enumerate(panel, start=t):
                    blocks = [a & b for a in blocks for b in single[slot, column]]
                entries.append((sum(1 << j for j in panel), panel, tuple(blocks)))
            out[t, size] = entries
    return out


TABLE = tables()
popcount = getattr(int, "bit_count", lambda x: bin(x).count("1"))


def succeeds(t, pair_at, occupied, live, panel_mask, blocks):
    left = N - t - (2 if t == pair_at else 1)
    if not left:
        for b in blocks:
            part = live & b
            if part & (part - 1):
                return False
        return True
    capacity = 3 ** left
    kids = []
    for b in blocks:
        part = live & b
        if not part & (part - 1):
            continue
        n = popcount(part)
        if n > capacity:
            return False
        kids.append((n, part))
    next_merge = pair_at if pair_at > t else -1
    for _, part in sorted(kids, reverse=True):
        if solve(N - left, next_merge, occupied | panel_mask, part) is None:
            return False
    return True


@lru_cache(maxsize=240_000)
def solve(t, pair_at, occupied, live):
    for mask, panel, blocks in TABLE[t, 2 if t == pair_at else 1]:
        if not (mask & occupied) and succeeds(t, pair_at, occupied, live, mask, blocks):
            return panel
    return None


def winning_tree(t, pair_at, occupied, live, prefix, panel, plan):
    plan[prefix] = list(panel)
    options = TABLE[t, len(panel)]
    mask, _, blocks = next(choice for choice in options if choice[1] == panel)
    occupied |= mask
    start = t + len(panel)
    if start == N:
        return
    merge = pair_at if pair_at > t else -1
    for digits, block in zip(itertools.product("012", repeat=len(panel)), blocks):
        part = live & block
        if part:
            child = solve(start, merge, occupied, part)
            assert child
            winning_tree(start, merge, occupied, part, prefix + "".join(digits), child, plan)


def obstruction(t, pair_at, occupied, live, choice):
    mask, panel, blocks = choice
    start = t + len(panel)
    merge = pair_at if pair_at > t else -1
    occupied |= mask
    replies = []
    for digits, block in zip(itertools.product("012", repeat=len(panel)), blocks):
        part = live & block
        count = popcount(part)
        if count > 3 ** (N - start):
            return "".join(digits), None
        if count > 1:
            replies.append((count, part, "".join(digits)))
    for _, part, digits in sorted(replies, reverse=True):
        if solve(start, merge, occupied, part) is None:
            children = [obstruction(start, merge, occupied, part, next_choice)
                        for next_choice in TABLE[start, 2 if start == merge else 1]
                        if not occupied & next_choice[0]]
            return digits, children
    raise AssertionError("Missing counterplay")


def certify():
    certificate = {}
    for m in range(5):
        wins, losses = {}, {}
        for choice in TABLE[0, 2 if m == 0 else 1]:
            mask, panel, blocks = choice
            if succeeds(0, m, 0, FULL, mask, blocks):
                plan = {}
                winning_tree(0, m, 0, FULL, "", panel, plan)
                wins[panel] = plan
            else:
                losses[panel] = obstruction(0, m, 0, FULL, choice)
        certificate[m] = dict(win=wins, lose=losses)
    return certificate


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Assertions must be enabled")
    import runpy
    verify = runpy.run_path(str(HERE / "verify.py"))["check"]
    proof = certify()
    stats = verify(proof)
    data = {
        "codewords_sha256": hashlib.sha256(json.dumps(
            ROWS, sort_keys=True, separators=(",", ":")).encode()).hexdigest(),
        "scenarios": len(SCENARIOS),
        "omitted_feedback_after_scan_1_based": {
            str(m+1): dict(stats[m], first_panels=len(v["win"]) + len(v["lose"]),
                           winning_first_panels_0_based=sorted(v["win"]))
            for m, v in proof.items()
        }
    }
    assert [sorted(v["win"]) for v in proof.values()] == [[(5, 11)], [], [], [], []]
    result = json.dumps(data, sort_keys=True, indent=2) + "\n"
    plan = json.dumps(proof[0]["win"][5, 11], sort_keys=True, separators=(",", ":")) + "\n"
    print(result, end="")
    import sys
    if sys.argv[1:] == ["--write"]:
        (HERE / "results.json").write_text(result)
        (HERE / "policy.json").write_text(plan)
    elif sys.argv[1:]:
        raise SystemExit("Use --write to regenerate the local results")
    else:
        assert result == (HERE / "results.json").read_text()
        assert plan == (HERE / "policy.json").read_text()
