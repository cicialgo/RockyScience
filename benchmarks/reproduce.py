"""Recompute paper Table 2 (RockyBench-80, 640 sessions) from aggregate counts and run offline unit checks, using only Python's standard library."""
import argparse
from fractions import Fraction
from hashlib import sha256
import json
from math import comb
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

RB80_PIN = '494b5a753630ee14bcb12ea613f55c990d74bd9fb1b8b8c80131e8b85d355125'


def require(ok):
    if not ok:
        raise ValueError("Invalid count or inconsistent table margins.")


def paired(v, s, different, n):
    """Recover the two discordant cells from both margins and their total."""
    delta = s - v
    require(0 <= v <= n and 0 <= s <= n and abs(delta) <= different <= min(v + s, 2 * n - v - s))
    require((different + delta) % 2 == 0)
    gains = (different + delta) // 2
    losses = different - gains
    if different == 0:
        return 0, 0, Fraction(1)
    tail = sum(comb(different, k) for k in range(min(gains, losses) + 1))
    return gains, losses, min(Fraction(1), Fraction(2 * tail, 2**different))


def holm(raw):
    result = {}
    high = Fraction(0)
    for i, key in enumerate(sorted(raw, key=raw.get)):
        high = max(high, min(Fraction(1), (len(raw) - i) * raw[key]))
        result[key] = high
    return result


def verify_and_print_rockybench80(here):
    rb_path = here / 'rockybench80.json'
    raw = rb_path.read_bytes()
    if sha256(raw).hexdigest() != RB80_PIN:
        raise ValueError("RockyBench-80 aggregate input does not match this release.")
    rb = json.loads(raw)
    per_task = rb['per_task']
    require(len(per_task) == 80 and rb['total_sessions'] == 640)
    dom_prefixes = ('RB-M', 'RB-P', 'RB-C', 'RB-S')

    # Verify per-task entries match aggregate cells and compute all 12 pairwise McNemar tests jointly
    pair_specs = [('S', 'O'), ('S', 'X'), ('S', 'V'), ('V', 'O'), ('V', 'X'), ('X', 'O')]
    raw_p = {}
    pair_details = {}
    for prov in ('flash', 'sol'):
        for arm in ('O', 'X', 'V', 'S'):
            agg = rb['aggregates'][prov][arm]
            calc_fields = [
                sum(per_task[tid][prov][arm][1] for tid in per_task if tid.startswith(pref))
                for pref in dom_prefixes
            ]
            calc_pub = sum(per_task[tid][prov][arm][0] for tid in per_task)
            calc_str = sum(per_task[tid][prov][arm][1] for tid in per_task)
            calc_fg = sum(
                1 for tid in per_task
                if per_task[tid][prov][arm][0] == 1 and per_task[tid][prov][arm][1] == 0
            )
            calc_saved = sum(per_task[tid][prov][arm][2] for tid in per_task)
            require(calc_fields == agg['fields'] and sum(calc_fields) == calc_str == agg['strong'])
            require(calc_pub == agg['public'] and calc_fg == agg['false_green'] and calc_saved == agg['saved_sessions'])

        for left, right in pair_specs:
            l_hits = sum(per_task[tid][prov][left][1] for tid in per_task)
            r_hits = sum(per_task[tid][prov][right][1] for tid in per_task)
            diff = sum(
                1 for tid in per_task
                if per_task[tid][prov][left][1] != per_task[tid][prov][right][1]
            )
            g, l, p = paired(r_hits, l_hits, diff, 80)
            key = (prov, left, right)
            raw_p[key] = p
            pair_details[key] = (g, l, p)

    adj_p = holm(raw_p)
    addendum_p = holm({k: v for k, v in raw_p.items() if 'V' in k[1:]})

    print("Table 2 · RockyBench-80 (640 sessions)    M/P/C/S (/20)     public   FG   calls   output tokens   strong (/80)   vs RockyScience")
    for prov in ('flash', 'sol'):
        for arm in ('O', 'X', 'V', 'S'):
            agg = rb['aggregates'][prov][arm]
            label = f"{prov:5} {rb['arms'][arm]}"
            vs_str = "--"
            if arm in ('O', 'X', 'V'):
                g, l, p = pair_details[(prov, 'S', arm)]
                vs_str = f"+{g}/-{l}  p={float(p):.4g} (Holm12={float(adj_p[(prov, 'S', arm)]):.4g})"
                if arm == 'V':
                    vs_str += f" [addendum6={float(addendum_p[(prov, 'S', 'V')]):.4g}]"
            pct = int(1000 * agg['strong'] / 80 + 0.5) / 10.0
            print(
                f"{label:26} {str(agg['fields']):18} {agg['public']:5} {agg['false_green']:4} "
                f"{agg['calls']:7} {agg['output_tokens']:15,}   {agg['strong']:2}/80 ({pct:5.1f}%)   {vs_str}"
            )
        gx, lx, px = pair_details[(prov, 'X', 'O')]
        print(f"  {prov:5} OpenScience vs OpenCode: +{gx}/-{lx}  exact p={float(px):.4g} (Holm12={float(adj_p[(prov, 'X', 'O')]):.4g})")

    # Saved-only sensitivity check on Flash (excluding 7 unexposed-bash episodes)
    saved_checks = []
    for base in ('O', 'X'):
        valid_ids = [
            tid for tid in sorted(per_task)
            if per_task[tid]['flash'][base][2] == 1 and per_task[tid]['flash']['S'][2] == 1
        ]
        b_hits = sum(per_task[tid]['flash'][base][1] for tid in valid_ids)
        s_hits = sum(per_task[tid]['flash']['S'][1] for tid in valid_ids)
        diff = sum(1 for tid in valid_ids if per_task[tid]['flash'][base][1] != per_task[tid]['flash']['S'][1])
        g, l, p = paired(b_hits, s_hits, diff, len(valid_ids))
        saved_checks.append(f"S vs {base}: {s_hits}/{len(valid_ids)} vs {b_hits}/{len(valid_ids)} (+{g}/-{l}, p={float(p):.4g})")
    print("Flash saved-only sensitivity: " + " | ".join(saved_checks))


def run_unit_checks(root):
    tests_dir = root / 'tests'
    require(tests_dir.is_dir())
    with tempfile.TemporaryDirectory() as home:
        env = {**os.environ, 'ROCKYSCIENCE_HOME': home, 'PYTHONDONTWRITEBYTECODE': '1'}
        proc = subprocess.run(
            [sys.executable, '-ESB', '-m', 'unittest', 'discover', '-s', 'tests', '-p', 'test_*.py'],
            cwd=root, stdin=subprocess.DEVNULL, capture_output=True, text=True, env=env,
        )
    if proc.returncode != 0:
        sys.stderr.write(proc.stdout + proc.stderr)
        raise SystemExit(proc.returncode)
    match = re.search(r'Ran (\d+) tests', proc.stderr)
    require(match is not None)
    total = int(match.group(1))
    require(total >= 267)
    skip_match = re.search(r'skipped=(\d+)', proc.stderr)
    skipped = int(skip_match.group(1)) if skip_match else 0
    extra = total - 267
    detail = f"267 core + {extra} benchmark/release checks" if extra else "267 core checks"
    print(f"Offline unit checks verified: {total} checks in tests/ ({detail}; skipped={skipped}).")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tables-only', action='store_true',
                        help='recompute Table 2 statistics without running the unit test suite')
    args = parser.parse_args()
    here = Path(__file__).resolve().parent
    root = here.parent
    verify_and_print_rockybench80(here)
    if not args.tables_only:
        print()
        run_unit_checks(root)
    print("\nThese are aggregate statistics. No submissions were graded.")


if __name__ == '__main__':
    main()
