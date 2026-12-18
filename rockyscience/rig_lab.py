"""Public teaching rig. Two quantized measurements and a nonlinear intervention.

All assignments and the example index are public. This demonstration has its
own parameters and does not read the archive or any research scoring code.
"""
from __future__ import annotations

from collections import defaultdict
from functools import lru_cache
from itertools import permutations
import math

from ._native import integer, number, kernel_rows
from .packs.physics_sim.instrument import ensure_physics_binary

CARTRIDGES = ((.50, .10, .54), (.58, .11, .88), (.65, .12, 1.44),
              (.72, .13, .72), (.83, .14, 1.20), (.92, .15, 1.83))
PROFILES = ((0, 0, 0, 0, 0, 0), (0, 1, 2, 3, 4, 5), (5, 4, 3, 2, 1, 0),
            (2, 5, 1, 4, 0, 3), (3, 0, 4, 1, 5, 2))
ACTIONS = tuple((w, tuple(.08*x for x in p)) for p in PROFILES for w in (.9, 1.2, 1.5))
ORDERS = tuple(permutations(range(6)))
WIDTH = .002
DRIVE = .4
EXAMPLE = 314


def response(order, action):
    """Eliminate each branch using exp(+i omega t) and solve for base motion."""
    w, loads = ACTIONS[action]
    terms = []
    for tag, load in zip(order, loads):
        mass, c, k = CARTRIDGES[tag]
        z = complex(k, c*w)
        inertia = (mass+load)*w*w
        terms.append(z*inertia/(z-inertia))
    base = complex(1.25-1.5*w*w, .18*w)
    total = complex(math.fsum(z.real for z in terms), math.fsum(z.imag for z in terms))
    return DRIVE/(base-total)


def direct(order, action):
    """Independent seven-coordinate force balance with pivoted elimination."""
    w, loads = ACTIONS[action]
    a = [[0j]*8 for _ in range(7)]
    a[0][0] = 1.25 + .18j*w - 1.5*w**2
    a[0][-1] = DRIVE
    for i, tag in enumerate(order, 1):
        m, c, k = CARTRIDGES[tag]
        impedance = k + 1j*w*c
        a[0][0] += impedance
        a[i][i] = impedance - w**2*(m+loads[i-1])
        a[i][0] = a[0][i] = -impedance
    for i in range(7):
        pivot = max(range(i, 7), key=lambda j: abs(a[j][i]))
        a[i], a[pivot] = a[pivot], a[i]
        p = a[i][i]
        a[i] = [v/p for v in a[i]]
        for j in range(7):
            if i != j:
                scale = a[j][i]
                a[j] = [x - scale*y for x, y in zip(a[j], a[i])]
    return a[0][-1]


def quantize(z, width):
    return round(z.real/width), round(z.imag/width)


@lru_cache(maxsize=45)
def readings(action, width=WIDTH):
    return tuple(quantize(response(p, action), width) for p in ORDERS)


def groups(ids, column):
    cells = defaultdict(list)
    for idx in ids:
        cells[column[idx]].append(idx)
    return cells.values()


def best(ids, actions, width=WIDTH):
    """Prefer more unique identifications, then fewer expected survivors."""
    def outcome(action):
        sizes = [len(cell) for cell in groups(ids, readings(action, width))]
        return -sizes.count(1), sum(n*n for n in sizes), action
    score, cost, action = min(outcome(j) for j in actions)
    return action, -score, cost


@lru_cache(maxsize=1)
def two_step(width=WIDTH):
    """Best first action after accounting for the best second at each bin."""
    menu = range(len(ACTIONS))
    options = []
    for first in menu:
        second = [a for a in menu if a != first]
        good = cost = 0
        for cell in groups(range(len(ORDERS)), readings(first, width)):
            _, unique, squares = best(cell, second, width)
            good += unique
            cost += squares
        options.append((-good, cost, first))
    return min(options)


def nonlinear(order):
    """A fresh drive frequency, cubic springs and an asymmetric load."""
    masses, dampings, stiffnesses = zip(*(CARTRIDGES[j] for j in order))
    w = 1.11
    values = (*masses, *dampings, *stiffnesses, .20, 0., .15, .35, .08, .26,
              .35, w, DRIVE, -1, -1, 0, 0)
    payload = "1\n" + " ".join(format(x, ".17g") for x in values) + "\n"
    kernel = ensure_physics_binary()
    coarse, = kernel_rows(kernel, ["rig_settle"], payload, [3])
    fine, = kernel_rows(kernel, ["rig_settle", "refine"], payload, [3])
    re, im, dissipation = fine
    # Mean drive power for x(t) = Re(X exp(i*w*t)) plus higher harmonics.
    drive_power = -.5*DRIVE*w*im
    return {"method": "C99 RK4", "response_re": re, "response_im": im,
            "step_error": max(abs(a-b) for a,b in zip(coarse,fine)), "input_power": drive_power,
            "dissipation": dissipation, "balance_error": abs(drive_power-dissipation)}


def _action(q):
    if q.keys() != {"action"}:
        raise ValueError('Supply {"action":N} with a setting from the menu.')
    return integer(q["action"], 0, len(ACTIONS)-1)


def _order(raw):
    if type(raw) is not list or len(raw) != 6 or {integer(x, 0, 5) for x in raw} != set(range(6)):
        raise ValueError("Order must contain the cartridge IDs 0 through 5 exactly once.")
    return tuple(raw)


class RigLab:
    fields = frozenset(("order", "power"))

    def __init__(self):
        self.observations = {}

    def describe(self):
        return {"title": "Identify six resonators, then predict their power under a new drive",
                "readings": "Choose two distinct settings. Complex amplitude bins have width 0.002.",
                "settings": "0..2 bare, 3..14 asymmetrically loaded. Use probe with op menu.",
                "first": 'probe {"op":"design"}', "measure": 'acquire {"action":N}',
                "after": "probe with op candidates, then op simulate and a six-ID order",
                "claim": "Report order and dimensionless mean dissipated power within 1e-6.",
                "remaining": 2-len(self.observations)}

    def acquire(self, q):
        action = _action(q)
        if action in self.observations or len(self.observations) >= 2:
            raise ValueError("Choose two distinct actions at most. Begin a new lab to reset.")
        value = quantize(direct(ORDERS[EXAMPLE], action), WIDTH)
        self.observations[action] = value
        return {"action": action, "bins_re_im": list(value), "remaining": 2-len(self.observations)}

    def _remaining(self):
        possible = range(len(ORDERS))
        for action, value in self.observations.items():
            col = readings(action)
            possible = [i for i in possible if col[i] == value]
        return possible

    def probe(self, q):
        op = q.get("op")
        if op == "simulate" and q.keys() == {"op", "order"}:
            return nonlinear(_order(q["order"]))
        if q.keys() != {"op"}:
            raise ValueError("Use an op and only its specified arguments.")
        if op == "menu":
            return {"actions": [[i, w, list(loads)] for i, (w, loads) in enumerate(ACTIONS)],
                    "columns": ["action", "frequency", "added masses"]}
        ids = self._remaining()
        if op == "candidates":
            return {"count": len(ids), "first_six": [list(ORDERS[i]) for i in ids[:6]],
                    "basis": "consistent with all acquired bins"}
        if op == "design":
            if len(self.observations) == 2:
                raise ValueError("No measurements left. Probe candidates or simulate an order.")
            actions = [a for a in range(len(ACTIONS)) if a not in self.observations]
            action, unique, cost = best(ids, actions)
            result = {"action": action, "possible_orders": len(ids), "reads_planned": 1,
                      "unique_after_plan": unique, "expected_remaining": cost/len(ids)}
            if not self.observations:
                negative, cost, first = two_step()
                result.update(action=first, reads_planned=2, unique_after_plan=-negative,
                              expected_remaining=cost/len(ids), best_single_action=action)
            return result
        raise ValueError("Use menu, candidates, design or simulate with order.")

    def check(self, q):
        if q.keys() != self.fields:
            raise ValueError("Provide order and power.")
        order = _order(q["order"])
        power = number(q["power"], minimum=0)
        if len(self.observations) < 2:
            return {"pass": False, "reason": "Acquire two distinct readings first."}
        ids = self._remaining()
        if len(ids) != 1:
            return {"pass": False, "reason": "Readings do not identify a unique order.",
                    "consistent_orders": len(ids)}
        if order != ORDERS[ids[0]]:
            return {"pass": False, "reason": "Reported order violates an observed bin."}
        simulation = nonlinear(order)
        residual = abs(simulation["dissipation"]-power)
        gap = simulation["balance_error"]
        return {"pass": max(residual, gap, simulation["step_error"]) <= 1e-6,
                "power_error": residual, "step_error": simulation["step_error"],
                "balance_error": gap, "limit": 1e-6}
