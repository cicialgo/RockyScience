"""Independent binary64 enumeration and one-error sphere check of the certificate."""
from fractions import Fraction
from itertools import combinations
import json
import math
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
import transfer


def reference(bonds, d):
    """Evaluate the public spin law by summing all 256 Boltzmann weights."""
    h = [.55 * math.sin((d+1)*(j+1)*1.7) + .30 * math.cos((d+3)*(2*j+1)*.41)
         for j in range(8)]
    readout = [math.cos((d+2)*(j+3)*.93) for j in range(8)]
    total = first = second = 0.
    for index in range(256):
        s = tuple(1 - 2*((index >> j) & 1) for j in range(8))
        weight = math.exp(sum(s[j]*(h[j]+s[(j+1)%8]*bonds[j]) for j in range(8)))
        signal = sum(s[j]*readout[j] for j in range(8))
        total += weight
        first += weight * signal
        second += weight * signal * signal
    return {"mean": first/total, "variance": second/total - (first/total)**2}


def distance_bound(value, interval):
    """Round the worst endpoint discrepancy upward to units of 10^-60."""
    exact = Fraction(value) * transfer.Q
    return math.ceil(max(abs(exact - endpoint) for endpoint in interval))


def compare(simulator):
    maxima = {"mean": 0, "variance": 0, "contrast": 0}
    computed = {}
    words = {}
    for d in range(16):
        column = {}
        for pair in combinations(range(8), 2):
            bonds = [-.53 if j in pair else .71 for j in range(8)]
            column[pair] = simulator(bonds, d)
        baseline = sum(r["mean"] for r in column.values()) / 28
        for pair, row in column.items():
            computed[d, pair] = dict(row, contrast=row["mean"] - baseline)
    for d, pair, m, v, x, y in transfer.table():
        row = computed[d, pair]
        c = row["contrast"]
        digit = 0 if c <= -.32 else 2 if c > .32 else 1
        if digit != y:
            raise ArithmeticError((d, pair, digit, y))
        words[pair] = words.get(pair, "") + str(digit)
        for name, interval in zip(("mean", "variance", "contrast"), (m, v, x)):
            maxima[name] = max(maxima[name], distance_bound(row[name], interval))
    return {key: transfer.as_decimal(value) for key, value in maxima.items()}, words


def disjoint(words, ids):
    """Encode all radius-one ternary balls as integers. Reject any collision."""
    full = set()
    for digits in words:
        center = sum(digits[i] for i in ids)
        if center in full:
            return False
        full.add(center)
        for i in ids:
            base = center - digits[i]
            step = 3**i
            for note in (0, step, 2*step):
                if note == digits[i]:
                    continue
                point = base + note
                if point in full:
                    return False
                full.add(point)
    return True


def main():
    cert = transfer.certificate()
    text = json.dumps(cert, indent=2, sort_keys=True) + "\n"
    if (ROOT / "certificate.json").read_bytes() != text.encode("ascii"):
        raise ArithmeticError("Certificate differs")
    maxima, words = compare(reference)
    if any(Fraction(x) > Fraction(1, 10**10) for x in maxima.values()):
        raise ArithmeticError("Direct enumeration discrepancy")
    print("Certified upper bounds on binary64 discrepancies")
    for kind, number in maxima.items():
        print(kind, number)
    enc = [tuple(int(x)*3**i for i, x in enumerate(word)) for word in words.values()]
    for n in (8, 9):
        accepted = [ids for ids in combinations(range(16), n) if disjoint(enc, ids)]
        if accepted != cert["fixed_scan_distribution"][n].get("all_shortest_robust_subsets", []):
            raise ArithmeticError("Radius-one spheres disagree")
        print("Disjoint ternary balls at size", n, len(accepted))
    print("448 digits and the fixed-panel optimum independently verified.")


if __name__ == "__main__":
    main()
