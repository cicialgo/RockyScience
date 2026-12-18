"""Public magnetic teaching experiment. The experiment runs entirely in memory."""
from hashlib import sha256
import json

from .model import BUDGET, PAIRS, moments, pair_id, possible, reading, require, scan_id, specimen
from .policies import decode, design, follow, verify, walk

__all__ = ["MagnetLab", "design", "moments", "verify"]


def _text(record):
    return json.dumps(record, separators=(",", ":"), allow_nan=False)


class MagnetLab:
    """Compatible with RockyScience LabSession, including its deterministic replay."""

    fields = frozenset({"pair", "policy"})

    def __init__(self):
        self._trace = ()
        self._sample = None

    def describe(self):
        return {
            "title": "Magnet | Identify two reversed bonds with up to one faulty channel",
            "objective": "Distinguish 28 possible pairs using at most six different scans from 0 to 15.",
            "model": "Eight Ising spins. Pickup mean centered over all pairs. Digit 0 at or below "
                     "-0.32, 2 above 0.32, 1 in between.",
            "first_read": 'acquire {"scan":"auto","pair":[2,6],"fault":[3,1]}',
            "specimen": "Choose pair and fault on the first read only. Defaults are pair [0,1] and "
                        "no fault. Fault [d,k] adds k=1 or 2 modulo three on scan d.",
            "next_read": 'acquire {"scan":"auto"} or acquire {"scan":3}',
            "probes": ["design", "state", "next", "moments", "walk", "verify"],
            "policy": "Use auto, a fixed list, or a 364-character ternary tree. "
                      "The guide builds a complete example for a chosen synthetic specimen.",
            "claim": "Submit the pair and a policy that follows your trace, stops there and "
                     "identifies every specimen within six scans despite one wrong digit.",
            "remaining": BUDGET - len(self._trace),
        }

    @staticmethod
    def example():
        pair = [2, 6]
        code = design()
        chosen = {"pair": pair, "fault": [int(code[0], 16), 1]}
        count = len(walk(code, *specimen(chosen)))
        return ["lab magnet", 'probe {"op":"verify","policy":[0,1,2,3,4,5]}',
                'probe {"op":"design"}', "acquire " + _text(dict(chosen, scan="auto")),
                'probe {"op":"state"}'] + ['acquire {"scan":"auto"}']*(count-1) + [
                "check " + _text({"pair": pair, "policy": "auto"})]

    def acquire(self, request):
        bounds = {"scan", "policy"} if self._trace else {"scan", "policy", "pair", "fault"}
        require(type(request) is dict and request.keys() <= bounds and
                len(request.keys() & {"scan", "policy"}) == 1,
                "Supply scan or policy. Only the first read accepts pair and fault.")
        require(len(self._trace) < BUDGET, "Six scans used. Check your policy or restart.")
        sample = self._sample if self._trace else specimen(request)
        if "policy" in request or request.get("scan") == "auto":
            d = follow(decode(request.get("policy", "auto")), self._trace)
            require(d is not None, "Policy has stopped. Check your pair and policy.")
        else:
            d = scan_id(request["scan"])
        require(all(d != j for j, _ in self._trace), "Choose a different scan.")
        b = reading(*sample, d)
        self._sample = sample
        self._trace += ((d, b),)
        candidates = possible(self._trace)
        result = dict(scan=d, digit=b, remaining=BUDGET-len(self._trace), candidates=len(candidates))
        if len(candidates) == 1:
            result["identified"] = candidates[0]
        return result

    def probe(self, obj):
        require(type(obj) is dict and type(obj.get("op")) is str, "Specify a probe operation.")
        op = obj["op"]
        if obj == {"op": "design"}:
            policy = design()
            return dict(policy=policy, first=int(policy[0], 16), **verify(policy))
        if obj == {"op": "state"}:
            return dict(trace=[list(row) for row in self._trace], possible=possible(self._trace),
                        remaining=BUDGET-len(self._trace))
        if op == "next" and obj.keys() <= {"op", "policy"}:
            d = follow(decode(obj.get("policy", "auto")), self._trace)
            require(d is None or len(self._trace) < BUDGET, "Policy exceeds the six-scan budget.")
            return dict(next=d, stopped=d is None, remaining=BUDGET-len(self._trace))
        if op == "moments" and obj.keys() == {"op", "pair", "scan"}:
            return moments(obj["pair"], obj["scan"])
        if op == "verify" and obj.keys() == {"op", "policy"}:
            return verify(obj["policy"])
        if op == "walk" and obj.keys() <= {"op", "policy", "pair", "fault"}:
            code = decode(obj.get("policy", "auto"))
            trace = walk(code, *specimen(obj))
            return dict(trace=[list(row) for row in trace], possible=possible(trace),
                        within_budget=len(trace) <= BUDGET)
        raise ValueError("Use design, state, next, moments, walk or verify with the documented fields.")

    def check(self, answer):
        try:
            require(type(answer) is dict and answer.keys() == self.fields,
                    "Supply exactly pair and policy.")
            index = pair_id(answer["pair"])
            code = decode(answer["policy"])
            require(self._trace and follow(code, self._trace) is None,
                    "Complete the experiment through the policy's stopping point.")
            require(possible(self._trace) == [list(PAIRS[index])],
                    "Your transcript must identify exactly the claimed pair.")
            report = verify(answer["policy"])
            report["pass"] = report["robust"] and report["within_budget"]
            report["policy_sha256"] = sha256(_text(code).encode("ascii")).hexdigest()
            return report
        except ValueError as exc:
            return {"pass": False, "reason": str(exc)}
