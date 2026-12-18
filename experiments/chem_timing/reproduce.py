"""Recompute and validate all eight information schedules, offline."""
import json
import sys
from itertools import combinations
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import timing
import verify


def run():
    s = timing.SCHEDULES
    cuts = {tuple(sorted(timing.checkpoints(x))) for x in s}
    verify.require(cuts == {z for k in range(4) for z in combinations((1,2,3),k)}
                   and all(sum(x)==4 and min(x)>0 for x in s), 'Schedule coverage')
    targets, signals = timing.observations()
    engine = timing.Optimizer(targets,signals)
    risks = engine.solve()
    verify.close(risks[(4,)],.562935832073136)
    verify.close(risks[(1,1,1,1)],.3645243816787579)
    nested = 0
    for a in s:
        for b in s:
            if timing.checkpoints(a) < timing.checkpoints(b):
                verify.require(risks[b]<=risks[a]+5.e-11,'Unexpected increase under refinement')
                nested += 1
    verify.require(nested==19,'Missing nested comparisons')
    law = verify.law_matrix(signals)
    other = verify.second_solver(s,targets,law)
    replay = {x:verify.forward(x,engine.policy,targets,law) for x in s}
    for x in s:
        verify.close(risks[x],other[x])
        verify.close(risks[x],replay[x])
    winners = []
    for n in range(4):
        best = min((x for x in s if len(x)==n+1),key=risks.get)
        winners.append(dict(feedback_count=n, schedule=timing.label(best), risk=risks[best]))
    # Exploratory only. Report every second difference on the three-cut lattice.
    by_cuts = {frozenset(timing.checkpoints(x)):risks[x] for x in s}
    contrasts = []
    for i,j in combinations((1,2,3),2):
        for base in (frozenset(),frozenset({1,2,3}-{i,j})):
            difference = (by_cuts[base] - by_cuts[base|{i}] -
                          by_cuts[base|{j}] + by_cuts[base|{i,j}])
            contrasts.append(dict(cuts=[i,j], given=sorted(base), difference=difference))
    tests = dict(terminal_histories=len(engine.leaves), nested_checks=nested,
                 max_abs_elimination_gap=max(abs(risks[x]-other[x]) for x in s),
                 max_abs_forward_gap=max(abs(risks[x]-replay[x]) for x in s),
                 **verify.gradient_checks())
    return dict(schedules=timing.summarize(risks), best_by_feedback_count=winners,
                post_hoc_second_differences=contrasts, checks=tests)


if __name__ == '__main__':
    print(json.dumps(run(), indent=2, allow_nan=False))
