"""Exact finite design for eight schedules, with feedback only at batch boundaries."""
from collections import Counter
from hashlib import sha256
from itertools import combinations, product
from math import dist, erfc, fsum, sqrt
from pathlib import Path
import sys

BASE = Path(__file__).resolve().parent
PIN = '98e36b23c3d6aba17ccdd0b4c62adb26a22ec3d6a1665a7c85fb03db280b92c8'
if sha256((BASE / 'prior.json').read_bytes()).hexdigest() != PIN:
    raise ValueError("Unexpected force-field prior")
sys.path.insert(0, str(BASE))
import fields

D = fields.D
MENU = tuple(range(len(D['probes'])))
SCHEDULES = ((4,), (1, 3), (2, 2), (3, 1), (1, 1, 2), (1, 2, 1), (2, 1, 1), (1, 1, 1, 1))
OUTCOMES = {k: tuple(product(range(3), repeat=k)) for k in range(1, 5)}


def observations():
    targets, projections = [], []
    for w in D['weights']:
        x = fields.trajectory(w, D['steps'], 0.)
        targets.append(tuple(v / scale for v, scale in zip(x, D['scales'])))
        projections.append(fields.readout(w))
    signals = []
    for column in zip(*projections):
        center = fsum(column) / len(column)
        signals.append(tuple(x - center for x in column))
    return targets, signals


def probabilities(mu):
    # Tail differences on the same side of the origin avoid cancellation.
    a = (mu - D['edge']) / (sqrt(2.) * D['sigma'])
    b = (mu + D['edge']) / (sqrt(2.) * D['sigma'])
    left = erfc(b) / 2
    right = erfc(-a) / 2
    if a > 0:
        mid = erfc(a) / 2 - left
    elif b < 0:
        mid = erfc(-b) / 2 - right
    else:
        mid = 1. - left - right
    if min(left, mid, right) < 0 or abs(left + mid + right - 1.) > 1.e-14:
        raise ArithmeticError("Invalid bin probability")
    return left, mid, right


class Optimizer:
    """Value is the unconditional loss contributed by a measurement history."""
    def __init__(self, targets, signals):
        self.targets = targets
        self.prior = [p / len(targets) for x in targets for p in D['shift_prob']]
        self.law = []
        for row in signals:
            masses = [probabilities(x + b) for x in row for b in D['shift']]
            self.law.extend(zip(*masses))
        self.leaves = {}
        self.policy = {}
        self.values = {}
        self.examined = Counter()

    def loss(self, history):
        # Event 3*j+y pairs setting j with its labeled response y. One shared
        # offset remains latent until all four likelihoods have been multiplied.
        if history in self.leaves:
            return self.leaves[history]
        joint = self.prior
        for event in history:
            joint = [w * p for w, p in zip(joint, self.law[event])]
        mass = [sum(joint[i:i+3]) for i in range(0, len(joint), 3)]
        probability = fsum(mass)
        if not probability > 0:
            raise ArithmeticError("Vanishing leaf probability")
        mean = tuple(fsum(w*x for w,x in zip(mass,col)) / probability
                     for col in zip(*self.targets))
        loss = fsum(w * dist(x, mean)**2 for w, x in zip(mass, self.targets))
        self.leaves[history] = loss
        return loss

    def value(self, remaining, history=()):
        if not remaining:
            return self.loss(history)
        key = remaining, history
        if key not in self.values:
            unused = sorted(set(MENU) - {event // 3 for event in history})
            width = remaining[0]
            best = (float('inf'), ())
            for batch in combinations(unused, width):
                # Each batch is chosen before any of its bin values are known.
                self.examined[remaining] += 1
                costs = []
                for bins in OUTCOMES[width]:
                    events = tuple(3*j + y for j, y in zip(batch, bins))
                    child = tuple(sorted(history + events))
                    costs.append(self.value(remaining[1:], child))
                best = min(best, (fsum(costs), batch))
            self.values[key], self.policy[key] = best
        return self.values[key]

    def solve(self):
        risks = {s:self.value(s) for s in SCHEDULES}
        if len(self.leaves) != 495 * 81:
            raise ArithmeticError("Incomplete terminal table")
        return risks


def label(s):
    return '+'.join(map(str, s))


def checkpoints(s):
    return {sum(s[:i]) for i in range(1, len(s))}


def summarize(risks):
    fixed, full = risks[(4,)], risks[(1, 1, 1, 1)]
    result = []
    for s in SCHEDULES:
        risk = risks[s]
        result.append(dict(schedule=label(s), feedback_after=sorted(checkpoints(s)),
                           risk=risk, recovered_pct=100*((fixed-risk)/(fixed-full)),
                           reduction_from_fixed_pct=100*(fixed-risk)/fixed))
    return result


if __name__ == '__main__':
    import json
    print(json.dumps(summarize(Optimizer(*observations()).solve()), indent=2))
