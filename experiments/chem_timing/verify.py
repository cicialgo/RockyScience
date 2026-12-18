"""Independent elimination over the full design table and forward policy replay."""
from collections import defaultdict
from itertools import combinations, product
from math import erfc, fsum, isfinite, prod, sqrt
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fields
from fields import D

BINS = range(3)
LATENTS = tuple(zip(D['shift'], D['shift_prob']))
FIELDS = range(12)
EDGES = tuple(combinations(FIELDS, 2))


def require(ok, message):
    if not ok:
        raise ValueError(message)


def close(x, y, tol=5e-11):
    if not isfinite(x) or not isfinite(y) or abs(x-y) > tol:
        raise ArithmeticError((x, y, tol))


def law_matrix(signals):
    """An independent expression uses symmetry of the middle bin."""
    law = {}
    for j, row in enumerate(signals):
        for i, x in enumerate(row):
            for b, _ in LATENTS:
                m = x + b
                edge = D['edge']
                scale = sqrt(2.) * D['sigma']
                mid = (erfc((abs(m)-edge)/scale) - erfc((abs(m)+edge)/scale))/2
                law[j,i,b] = erfc((m+edge)/scale)/2, mid, erfc((edge-m)/scale)/2
                require(min(law[j,i,b]) >= 0, 'Negative likelihood')
                close(sum(law[j,i,b]), 1.)
    return law


def masses(history, law):
    # Here history consists of explicit pairs (probe, bin), in any order.
    return tuple(fsum(p*prod(law[j,i,b][v] for j,v in history)
                      for b,p in LATENTS)/len(FIELDS) for i in FIELDS)


def distance2(a,b):
    return fsum((x-y)**2 for x,y in zip(a,b))


def terminal(targets, law):
    # Variance via pairwise distances avoids computing a posterior mean.
    differences = [(i,j,distance2(targets[i],targets[j])) for i,j in EDGES]
    values = {}
    for choice in combinations(range(12),4):
        probs = []
        for bins in product(BINS,repeat=4):
            history = tuple(zip(choice,bins))
            w = masses(history,law)
            probs.append(fsum(w))
            require(probs[-1]>0, 'Empty posterior')
            values[history] = fsum(w[i]*w[j]*d for i,j,d in differences) / probs[-1]
        close(fsum(probs),1.)
    require(len(values)==40095, 'Wrong terminal count')
    return values


def remove_batch(values, width):
    """Obtain the previous stage by summing over all labels of the removed probes."""
    n = len(next(iter(values)))
    require(1 <= width <= n, 'Invalid batch size')
    splits = [(deleted, tuple(k for k in range(n) if k not in deleted))
              for deleted in combinations(range(n), width)]
    candidates = defaultdict(list)
    for history, val in values.items():
        for deleted, kept in splits:
            h = tuple(history[k] for k in kept)
            probes = tuple(history[k][0] for k in deleted)
            candidates[h,probes].append(val)
    minimum = {}
    for (h,_), children in candidates.items():
        require(len(children)==3**width, 'Missing batch response')
        minimum[h] = min(minimum.get(h,float('inf')),fsum(children))
    return minimum


def second_solver(schedules, targets, law):
    layers = {():terminal(targets,law)}
    for s in schedules:
        suffix = ()
        for width in reversed(s):
            parent = (width,) + suffix
            if parent not in layers:
                layers[parent] = remove_batch(layers[suffix],width)
            suffix = parent
    return {s:layers[s][()] for s in schedules}


def forward(schedule, policy, targets, law):
    """Follow each labeled response string. A batch is fetched before its responses."""
    probabilities, errors, leaves = [], [], set()
    for seq in product(BINS,repeat=4):
        history = []
        for i, width in enumerate(schedule):
            key = tuple(sorted(3*j+y for j,y in history))
            action = policy[schedule[i:],key]
            require(len(action)==width and len(set(action))==width and
                    all(type(j) is int and 0<=j<12 and j not in dict(history) for j in action),
                    'Invalid batch or repeated setting')
            start = len(history)
            history.extend(zip(action,seq[start:start+width]))
        require(len(history)==4, 'Wrong budget')
        leaves.add(tuple(sorted(history)))
        w = masses(history,law)
        total = fsum(w)
        probabilities.append(total)
        means = [fsum(p*x for p,x in zip(w,col))/total for col in zip(*targets)]
        errors.append(fsum(p*distance2(x,means) for x,p in zip(targets,w)))
    require(len(leaves)==81, 'Incomplete policy')
    close(fsum(probabilities),1.)
    return fsum(errors)


def gradient_checks():
    # Endpoints use the same Verlet trajectories with real mass perturbations.
    def diff(f):
        h = 1.e-4
        return (8*(f(h/2)-f(-h/2)) - (f(h)-f(-h)))/(6*h)

    def energy(x,w):
        # Scalar energy, independent of fields.force and its analytic derivatives.
        rho = [0.]*4
        total = []
        for i,j in combinations(range(4),2):
            r = sqrt(distance2(x[i],x[j]))
            basis = [exp(-D['spread']*(r-c)**2) for c in D['centers']]
            rho[i] += basis[2]
            rho[j] += basis[2]
            k = j-i-1
            total.append((.7/r)**12 + .5*fields.K[k]*(r-fields.BOND[k])**2
                         + fsum(a*b for a,b in zip(w[:4],basis)))
        return fsum(total) + w[4]*fsum(a*a for a in rho)

    from math import exp
    mass_error, force_error = [], []
    for w in D['weights']:
        approx = diff(lambda step:fields.trajectory(w,D['steps'],step)[0])
        mass_error.append(abs(approx-fields.trajectory(w,D['steps'],0.)[2]))
        for (i,j,x), observed in zip(D['probes'],fields.readout(w)):
            r = sqrt(distance2(x[i],x[j]))
            def stretched(step):
                y = [list(row) for row in x]
                for k in range(3):
                    u = step*(x[i][k]-x[j][k])/(2*r)
                    y[i][k] += u
                    y[j][k] -= u
                return energy(y,w)
            force_error.append(abs(diff(stretched)+observed))
    require(len(mass_error)==12 and len(force_error)==144, 'Incomplete gradient test')
    close(max(mass_error),0.,1.e-7)
    close(max(force_error),0.,1.e-7)
    return dict(max_abs_log_mass_error=max(mass_error), max_abs_force_projection_error=max(force_error))
