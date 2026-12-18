"""Verify all binary menus by exact decoding with the public workbench."""
from collections import defaultdict
import csv
from itertools import combinations
from pathlib import Path
import json
import sys
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2]))
sys.path.insert(0, str(HERE))
from independent import spectra
from rockyscience.observability.feedback import evaluate


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sample(settings, codes):
    return [dict(q=q//5, band=q%5, code=v) for q,v in zip(settings, codes)]


def decode(codebook, opening, menu):
    # Group by observed first batch, including corruptions that have yet to occur.
    # Check injectivity of the full y+z record and perform independent nearest
    # neighbor decoding on each completed observation with its actual settings.
    groups = defaultdict(list)
    for model, line in enumerate(codebook):
        ideal = tuple(line[i] for i in opening)
        groups[ideal].append((model, None))
        for pos, x in enumerate(ideal):
            for v in range(32):
                if v != x:
                    obs = ideal[:pos] + (v,) + ideal[pos+1:]
                    groups[obs].append((model, pos))
    transcripts = set()
    use = [0, 0]
    for observed, entries in groups.items():
        left = sample(opening, observed)
        if len(entries) == 1:
            # The ring is already identified. Finish the fixed protocol on branch 0.
            bit = 0
        else:
            outcome = evaluate(left, [list(z) for z in menu])
            require(outcome["status"] == "continue", "no permitted continuation")
            bit = outcome["command_bit"]
            require(bit in (0, 1) and outcome["selected_suffix"] == list(menu[bit]), "command")
        suffix = menu[bit]
        for model, previous_error in entries:
            ideal = tuple(codebook[model][i] for i in suffix)
            variants = [ideal]
            if previous_error is None:
                variants += [ideal[:pos] + (v,) + ideal[pos+1:]
                             for pos, x in enumerate(ideal) for v in range(32) if v != x]
            for reply in variants:
                dec = evaluate(left + sample(suffix, reply))
                require(dec["status"] == "identified" and dec["candidates"] == [model],
                        "wrong ring or incomplete decoding")
                use[bit] += 1
                transcripts.add(observed + reply)
    require(len(transcripts) == sum(use) == 4992 and min(use) > 0, "coverage")
    return use


def pairs(codebook, opening):
    """A reply rules out one menu entry if any two suffix balls overlap."""
    histories = defaultdict(list)
    for i, row in enumerate(codebook):
        x = tuple(row[j] for j in opening)
        histories[x].append((i, 0))
        for pos, v in enumerate(x):
            for replacement in range(32):
                if replacement != v:
                    histories[x[:pos]+(replacement,)+x[pos+1:]].append((i,1))
    clauses = {tuple(sorted((x,y,3-a-b) for (x,a),(y,b) in combinations(v,2)))
               for v in histories.values() if len(v)>1}
    violations = {}
    for suffix in combinations(sorted(set(range(25))-set(opening)),5-len(opening)):
        bad = {index for index, pairs in enumerate(clauses)
               if any(sum(codebook[x][j]!=codebook[y][j] for j in suffix) < required
                      for x,y,required in pairs)}
        require(bad, "unexpected fixed solution")
        violations[suffix] = bad
    return [pair for pair in combinations(violations, 2)
            if violations[pair[0]].isdisjoint(violations[pair[1]])]


def main():
    codebook = spectra()
    checks = []
    with (HERE/'commands.csv').open(encoding="utf8") as f:
        for r in csv.DictReader(f):
            if int(r["entries"]) != 2:
                continue
            opening = tuple(map(int,r["opening"].split()))
            menus = pairs(codebook,opening)
            require(len(menus) == int(r["two_entry_tables"]), "binary census")
            for menu in menus:
                counts = decode(codebook,opening,menu)
                checks.append(dict(opening=opening,menu=menu,uses=counts))
    require(len(checks)==50,"number of menus")
    print(json.dumps(dict(menus=checks, scenarios=sum(sum(z["uses"]) for z in checks)),
                     sort_keys=True,separators=(",",":")))


if __name__ == "__main__":
    main()
