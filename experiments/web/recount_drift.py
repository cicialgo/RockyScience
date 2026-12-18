"""Replay reading orders from aggregate frequencies, Python 3.10+, offline."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path


def check(ok, label):
    if not ok:
        raise ArithmeticError(label)


def read():
    blob = Path(__file__).with_name("drift.json").read_bytes()
    check(sha256(blob).hexdigest() == "f01faf8c1f20255a975f29470464318530a025cd1bc8e137fde508821cd015eb",
          "frequency digest")
    data = json.loads(blob)
    check(data["methods"] == ["naive", "1", "4", "16", "64"] and len(data["topics"]) == 6, "design")
    for group in data["topics"]:
        check(sum(row[-1] for row in group) == 135, "topic size")
        for final, weight, *masks, count in group:
            check(final in ("match", "other", "none") and weight in (0, 1, 2) and count > 0, "row")
            check(len(masks) == 5 and all(0 <= k < 8 for k in masks), "three stop flags")
            check(final == "none" or not any(masks[1:]), "lost citation")
            check(all(a | b == b for a, b in zip(masks[1:], masks[2:])), "refinement")
    return data


def summarize(groups, index, order):
    totals = Counter()
    for group in groups:
        for final, weight, *masks, count in group:
            mask = 0 if index is None else masks[index]
            left = {"gap": weight, "left": 2, "right": 0, "coin": 1}[order]
            for bit, units in [(2, left), (4, 2-left)]:
                n = count * units / 2
                views = 4 if mask & 1 else 5 if mask & bit else 6
                totals[views] += n
                totals["saved"] += n * (6 - views)
                if views < 6 and final != "none":
                    totals["lost_" + final] += n
                totals["none" if views < 6 else final] += n
    return totals


COLUMNS = [4, 5, 6, "saved", "match", "other", "none", "lost_match", "lost_other"]


def report(label, c):
    print(label, *(f"{c[k]:g}" for k in COLUMNS), sep=",")


def main():
    data = read()
    groups = data["topics"]
    print("topic,method,order,stop4,stop5,read6,saved,matching,other,abstain,lost_matching,lost_other")
    for i, label in [(None, "read-all"), *enumerate(data["methods"])]:
        for order in ["gap", "left", "right", "coin"]:
            c = summarize(groups, i, order)
            check(c["match"]+c["lost_match"] == 54 and c["other"]+c["lost_other"] == 9, "reference counts")
            check(c[4]+c[5]+c[6] == 810 == c["none"]+c["match"]+c["other"], "display counts")
            if order == "gap":
                if label == "64":
                    check([c[k] for k in COLUMNS] == [35, 393.5, 381.5, 463.5, 54, 9, 747, 0, 0], "bounded")
                if label == "naive":
                    check([c[k] for k in COLUMNS] == [370, 342, 98, 1082, 34, 7, 769, 20, 2], "naive")
            report(f"all,{label},{order}", c)
    for j, group in enumerate(groups, 1):
        for i, label in enumerate(data["methods"]):
            report(f"T{j},{label},gap", summarize([group], i, "gap"))


if __name__ == "__main__":
    main()
