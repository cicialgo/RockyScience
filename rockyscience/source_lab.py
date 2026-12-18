"""Choose a fourth report under three known source networks.

This teaching case uses the S301 source-choice study's public probability
model and the selected three-read example. The illustration fixes a synthetic
news feed. Only opened reports enter the inference. Each network is treated
as known in its own scenario.

MIT License

Copyright (c) 2026 rockycode contributors

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
"""
from __future__ import annotations

from fractions import Fraction
from itertools import combinations

_PRIOR = (19, 22, 24, 35)
_FLIPS = (2, 5, 10, 16, 3, 7, 9, 17)
_NETWORKS = ((0, 0, 0, 1, 2, 3, 4, 5),
             (0, 1, 2, 3, 4, 4, 4, 5),
             (1, 1, 1, 0, 1, 0, 0, 0))
_LOSS = ((0, 5, 6, 12), (3, 0, 9, 7), (2, 7, 0, 6), (6, 3, 4, 0))
_FEED = (1, 0, 1, 1, 1, 0, 0, 0)


def _masses(history, network):
    """P(history, state) on the common scale 100 * 500**4 for up to four reads."""
    result = []
    for state, prior in enumerate(_PRIOR):
        # Accumulate conditional likelihoods for each shared error being 0 or 1.
        likelihood = {}
        for report, bit in history:
            true_bit = state >> 1 if report < 4 else state & 1
            p = _FLIPS[report] if bit != true_bit else 100 - _FLIPS[report]
            group = network[report]
            normal, reversed_ = likelihood.get(group, (4, 1))
            likelihood[group] = (normal * p, reversed_ * (100 - p))
        weight = prior * 5 ** (4 - len(likelihood)) * 100 ** (4 - len(history))
        for normal, reversed_ in likelihood.values():
            weight *= normal + reversed_
        result.append(weight)
    return result


def _costs(weights):
    """Expected editorial cost by decision, still weighted by the event mass."""
    return [sum(m * loss for m, loss in zip(weights, column)) for column in zip(*_LOSS)]


def _branches(history, network, report):
    """Joint state weights for each possible final bit, in order 0, 1."""
    return [_masses(history + [(report, bit)], network) for bit in (0, 1)]


def _risk(branches):
    # Keep ties exact even when several rounded forecasts look equal.
    return Fraction(sum(min(_costs(row)) for row in branches), sum(map(sum, branches)))


def _valid_id(value):
    return type(value) is int and 0 <= value < 8


class SourceLab:
    """Meter three readings and evaluate a prospective fourth purchase."""

    fields = frozenset({"reports", "losses"})

    def __init__(self):
        self._history = []

    def _status(self):
        return {"budget": 3, "used": len(self._history), "remaining": 3 - len(self._history)}

    def describe(self) -> dict:
        return {
            **self._status(),
            "title": "S301 · Does a report share an upstream error?",
            "task": "After three reports, choose the fourth that minimizes expected editorial loss "
                    "in each known network. Publish the lowest-loss decision after seeing its bit.",
            "setting": "Fixed synthetic pilot. Reports 0-3 cover meeting participation target A, "
                       "4-7 cover staying within budget B. State and publication codes are 2A+B.",
            "prior_pct": list(_PRIOR),
            "loss_by_state_and_decision": [list(row) for row in _LOSS],
            "groups_by_network": [list(row) for row in _NETWORKS],
            "noise": "Each group shares a single 20% chance of reversal. Each report also "
                     "flips independently. Both errors combine by XOR.",
            "report_flip_pct": list(_FLIPS),
            "readings": [list(pair) for pair in self._history],
            "acquire": {"id": 2},
            "start": "Try IDs 2, 4 and 7, or any three distinct IDs.",
            "probes": [{"op": "posterior"}, {"op": "forecast", "id": 0}],
            "instructions": "Inspect the posterior any time. After three reads, forecast each "
                            "unread ID for free. Average the two row minima with weights 1-p1 and p1.",
            "fields": sorted(self.fields),
            "submit": "reports and losses each take a list in network order 0, 1, 2. "
                      "Use unread IDs and their expected losses within 1e-6. Ties count.",
        }

    def _unread(self, report):
        if not _valid_id(report) or any(i == report for i, _ in self._history):
            raise ValueError("Choose an unread integer report ID from 0 to 7.")

    def _require_three(self):
        if len(self._history) != 3:
            raise ValueError("Read three reports first.")

    def acquire(self, req: dict) -> dict:
        if type(req) is not dict or req.keys() != {"id"}:
            raise ValueError('Use acquire {"id":N}.')
        if len(self._history) == 3:
            raise ValueError("No readings left. Forecast a fourth report.")
        report = req["id"]
        self._unread(report)
        bit = _FEED[report]
        self._history.append((report, bit))
        return {"id": report, "bit": bit, **self._status()}

    def probe(self, req: dict) -> dict:
        if type(req) is dict and req == {"op": "posterior"}:
            rows = [_masses(self._history, network) for network in _NETWORKS]
            beliefs = [[Fraction(m, sum(row)) for m in row] for row in rows]
            return {"posterior_by_network": [list(map(float, p)) for p in beliefs],
                    "equal_pairs": [[a, b] for a, b in combinations(range(3), 2)
                                    if beliefs[a] == beliefs[b]]}
        if type(req) is not dict or req.keys() != {"op", "id"} or req["op"] != "forecast":
            raise ValueError("Choose posterior or forecast with one report ID.")
        self._require_three()
        report = req["id"]
        self._unread(report)
        forecasts = []
        for network in _NETWORKS:
            branches = _branches(self._history, network, report)
            forecasts.append({
                "p1": sum(branches[1]) / sum(map(sum, branches)),
                "decision_losses_by_bit": [[n / sum(row) for n in _costs(row)] for row in branches],
                "expected_loss": float(_risk(branches)),
            })
        return {"id": report, "forecast_by_network": forecasts}

    def check(self, answer: dict) -> dict:
        if (type(answer) is not dict or answer.keys() != self.fields or
                any(type(v) is not list or len(v) != 3 for v in answer.values())):
            raise ValueError("Supply three reports and three losses in network order.")
        for report in answer["reports"]:
            self._unread(report)
        if any(type(x) not in (int, float) or not 0 <= x <= 12 for x in answer["losses"]):
            raise ValueError("Expected a finite loss between 0 and 12 for each network.")
        if len(self._history) != 3:
            return {"pass": False, "reason": "Read three reports first."}
        used = {i for i, _ in self._history}
        for network, report, loss in zip(_NETWORKS, answer["reports"], answer["losses"]):
            risks = {i: _risk(_branches(self._history, network, i)) for i in range(8) if i not in used}
            if risks[report] != min(risks.values()) or abs(risks[report] - Fraction(loss)) > Fraction(1, 10**6):
                return {"pass": False, "reason": "Check the forecast for every unread report in each network."}
        return {"pass": True, "scope": "All three fourth-read choices and expected losses verified."}

    @staticmethod
    def example() -> list[str]:
        """Explore the published history and compare forecasts in report ID order."""
        return ["lab source", *['acquire {"id":%d}' % i for i in (2, 4, 7)],
                'probe {"op":"posterior"}',
                *['probe {"op":"forecast","id":%d}' % i for i in (0, 1, 3, 5, 6)]]
