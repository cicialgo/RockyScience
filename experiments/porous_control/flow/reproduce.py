"""Recompute the public finite-panel design study. No external assets or private evaluation host."""
import hashlib
import hmac
import json
import math
from fractions import Fraction
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from kernel import simulate
from control import _identify, _ls, _setpoint
from independent import validate_derivatives
from bound import gap


def require(ok,reason):
    if not ok:raise ValueError(reason)


def synthetic(index):
    marker=hashlib.sha256(f"PF01-independent-v1/{index}".encode("ascii")).digest()
    def coordinate(j):
        raw=hmac.digest(marker,f"PF01/a/{j}".encode("ascii"),"sha256")
        return .9+.4*(int.from_bytes(raw[:8],"big")/2**64)
    return [coordinate(j) for j in range(24)]


def acquire(a,d):
    p=[1.4+.4*math.cos(math.pi*(j+d)/6)+.2*math.sin(math.pi*(d+1)*(j+1)/11) for j in range(24)]
    u=simulate(a,p,(2*d-15)/15)["u"]
    vals=[round(.71*u[j]+.29*u[(j+1)%24],8) for j in range(d%4,24,4)]
    return dict(request=dict(scan=d),response=dict(readings=vals))


def terms(x,y):
    return [1.,x,y,x*x,x*y,y*y,x**3,x*x*y,x*y*y,y**3]


def steering(a,C,x,y):
    basis=terms(x,y)
    v=[math.fsum(c*t for c,t in zip(row,basis)) for row in C]
    p=[.6*v[i]+.2*(v[i-1]+v[(i+1)%12]) for i in range(12) for _ in range(2)]
    u=simulate(a,p,y)["u"]
    e=max(abs(.5*(u[2*i]+u[2*i+1])-(1+.18*x*math.sin(math.pi*i/6)
          +.15*y*math.cos(math.pi*i/3))) for i in range(12))
    return e,min(v),max(v)


def run(index):
    actual=synthetic(index)
    a=_identify([acquire(actual,d) for d in (0,5,10,15,2,9)])
    residual=max(abs(u-v) for u,v in zip(actual,a))
    nodes=[math.cos((2*k+1)*math.pi/8) for k in range(4)]
    model=[terms(x,y) for x in nodes for y in nodes]
    desired=[_setpoint(a,x,y) for x in nodes for y in nodes]
    grid=[i/4 for i in range(-4,5)]
    for degree,n in enumerate((1,3,6,10)):
        C=[_ls([row[:n] for row in model],z)+[0.]*(10-n) for z in zip(*desired)]
        errors,low,high=zip(*(steering(actual,C,x,y) for x in grid for y in grid))
        yield dict(member=index,degree=degree,drag_max=residual,velocity_max=max(errors),
                   max_x2=max(r[3] for r in C),lowest=min(low),highest=max(high))


def main():
    numbers = gap(Fraction(".00015"))
    proof = gap(Fraction(".00059"))
    require(proof["gap"]>0,"affine bound")
    minimum=float(Fraction(numbers["min_max_pure_quadratic"]))
    independent=validate_derivatives()
    for k in ("state_max","da_max","dp_max"):
        require(independent[k]<1e-11,k)
    rows=[r for idx in range(64) for r in run(idx)]
    table={}
    for degree in range(4):
        xs=rows[degree::4]
        require(len(xs)==64 and all(r["degree"]==degree for r in xs),"panel size")
        if degree<2:
            require(all(r["velocity_max"]>.00059 for r in xs),"affine contradiction")
        require(all(r["velocity_max"]>.00015 or r["max_x2"]>=minimum for r in xs),"quadratic condition")
        table[degree]=dict(media=len(xs),tracking=sum(r["velocity_max"]<=.00015 for r in xs),
                           worst_velocity=max(r["velocity_max"] for r in xs),
                           min_peak_x2=min(r["max_x2"] for r in xs),
                           minimum_drive=min(r["lowest"] for r in xs),maximum_drive=max(r["highest"] for r in xs))
    report=dict(settings_per_medium=81,media=64,tests=len(rows)*81,analytic_lower_bound=minimum,
                max_drag_error=max(r["drag_max"] for r in rows),independent=independent,orders=table)
    print(json.dumps(report,indent=2,sort_keys=True))


if __name__=="__main__":
    main()
