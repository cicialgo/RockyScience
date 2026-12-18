"""Recompute Table 2 and fixed-score stopping from anonymous count tables."""
from collections import Counter
from fractions import Fraction
from hashlib import sha256
from math import comb
from pathlib import Path
import json


INPUT = Path(__file__).resolve().with_name('counts.json')
DIGEST = '477ed78961e290f9f9b74f2654d36128a9e92354de0081b0ee8994de7555fc10'
READERS = ('BM25', 'OpenScholar')
HALF = Fraction(1, 2)
DISPLAYS = 6 * comb(3, 2) ** 2 * comb(6, 2)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def load(path=INPUT):
    blob = path.read_bytes()
    require(sha256(blob).hexdigest() == DIGEST, 'Unexpected count file digest')
    return json.loads(blob)


def bins(rows, width, key_width):
    seen = set()
    for row in rows:
        require(len(row) == width and all(type(v) is int for v in row), 'Invalid row')
        key = tuple(row[:key_width])
        require(key not in seen, 'Duplicate bin')
        seen.add(key)
        require(all(v >= 0 for v in row[key_width:]), 'Negative count')
        yield row


def left_probability(a, b, order):
    """Unthresholded unique leaders and sign(gap one minus gap two)."""
    require(a in (-1, 0, 1) and b in (-1, 0, 1) and order in (-1, 0, 1), 'Bad leader')
    require(a != -1 or order == (-1 if b != -1 else 0), 'First gap must be zero')
    require(b != -1 or order == (1 if a != -1 else 0), 'Second gap must be zero')
    leaders = (a,) if order > 0 else (b,) if order < 0 else (a, b)
    sources = set(leaders) - {-1}
    return (1 if 0 in sources else 0) if len(sources) == 1 else HALF


def retrieve(tables):
    """Pool evaluation counts at the frozen cutoffs, then choose a reopen policy."""
    totals = Counter()
    for visible, same, zero, one, both, proposed in bins(tables['initial'], 6, 2):
        require(visible in (0, 1, 2) and same in (0, 1), 'Bad display class')
        n = zero + one + both
        supported = visible == 2 and same == 1
        require((both <= proposed <= n) if supported else (proposed <= n - both),
                'Inconsistent joint proposal count')
        totals['displays'] += n
        totals['exact'] += both
        if visible == 2:
            totals['visible'] += n
            totals['visible_exact'] += both
        else:
            totals['with_empty'] += both
        totals['proposed'] += proposed
        if supported:
            totals['eligible'] += n
            totals['joint'] += both
        else:
            totals['negative'] += n
            totals['abstain'] += n - proposed
        if same and visible == 1:
            totals['partial'] += n

    for a, b, order, hit_left, hit_right in bins(tables['extension'], 5, 3):
        p = left_probability(a, b, order)
        totals['uniform'] += HALF * (hit_left + hit_right)
        totals['leader'] += p * hit_left + (1 - p) * hit_right
    # A missing reference passage belongs to only one paper.
    require(2 * totals['uniform'] <= totals['partial'], 'Too many recovered pairs')
    require(totals['displays'] == DISPLAYS, 'Coverage mismatch')
    return totals


def stop(winners, unread):
    """Two distinct passages from a single paper are necessary for citation."""
    return all(w + u < 2 for w, u in zip(winners, unread))


def reads(first, second, paper):
    if stop(first, (1, 1)):
        return 4
    unread = (0, 1) if paper == 0 else (1, 0)
    return 5 if stop(second, unread) else 6


def stopping(states):
    totals = Counter()
    for row in bins(states, 12, 11):
        a, b, order = row[:3]
        p = left_probability(a, b, order)
        first, left, right, full = [row[j:j + 2] for j in (3, 5, 7, 9)]
        n = row[-1]
        require(n > 0 and all(min(w) >= 0 and sum(w) <= 2 for w in (first, left, right, full)),
                'Invalid winner multiplicity')
        require(all(first[i] <= (a, b).count(i) for i in range(2)), 'Unknown winner')
        totals['displays'] += n
        totals['initial_joint'] += n * (max(first) == 2)
        exhaustive_joint = max(full) == 2
        totals['citations'] += n * exhaustive_joint
        totals['abstentions'] += n * (not exhaustive_joint)
        for side, view, weight in ((0, left, p), (1, right, 1 - p)):
            # Fixed scores and a fixed cutoff rule out a new winner among old passages.
            for i in (0, 1):
                require(view[i] <= first[i] + (side == i) and full[i] <= view[i] + (side != i),
                        'Inconsistent fixed-score transitions')
            at = reads(first, view, side)
            totals['at' + str(at)] += n * weight
            totals['uniform_added'] += n * HALF * (at - 4)
            totals['drift'] += n * weight * (at < 6 and exhaustive_joint)
    require(totals['displays'] == DISPLAYS == sum(totals['at' + str(v)] for v in (4, 5, 6)),
            'Stopping coverage mismatch')
    totals['budget'] = 2 * totals['displays']
    totals['added'] = totals['at5'] + 2 * totals['at6']
    totals['saved'] = totals['budget'] - totals['added']
    return totals


def reproduce(data):
    rows = {r: retrieve(data[r]) for r in READERS}
    for key in ('displays', 'eligible', 'negative', 'partial', 'visible'):
        require(rows['BM25'][key] == rows['OpenScholar'][key], 'Denominators differ')
    for counts in rows.values():
        require(counts['exact'] == counts['visible_exact'] + counts['with_empty'], 'Visibility partition')
    policy = stopping(data['states'])
    require(policy['initial_joint'] == rows['OpenScholar']['proposed'], 'Joint count mismatch')
    require(policy['drift'] == 0, 'Unsafe stop')
    return rows, policy


def main():
    rows, s = reproduce(load())
    print('Table 2                                   Eligible    BM25   OpenScholar')
    labels = [('Both exact including correct empty slots', 'displays', 'exact'),
              ('Both exact with both passages visible', 'visible', 'visible_exact'),
              ('Correct joint citation', 'eligible', 'joint'),
              ('Correct joint abstention', 'negative', 'abstain'),
              ('Reopen uniform random paper', 'partial', 'uniform'),
              ('Reopen larger-gap leading paper', 'partial', 'leader')]
    for name, denom, key in labels:
        print(f"{name:<42}{rows['BM25'][denom]:>8}{str(rows['BM25'][key]):>8}"
              f"{str(rows['OpenScholar'][key]):>14}")
    print(f"OpenScholar stopped at 4, 5 or 6 views on {s['at4']}, {s['at5']} and {s['at6']} displays.")
    print(f"Saved {s['saved']}/{s['budget']} follow-ups ({float(s['saved'] / s['budget']):.2%})")
    print(f"Saved {s['saved']}/{6 * DISPLAYS} total views ({float(s['saved'] / (6 * DISPLAYS)):.2%})")
    print(f"Used {s['added']} follow-ups with the leader and {float(s['uniform_added']):g} with a coin.")
    print(f"Exhaustive reading gave {s['citations']} citations and {s['abstentions']} abstentions."
          f" Early stopping changed {s['drift']} decisions.")


if __name__ == '__main__':
    main()
