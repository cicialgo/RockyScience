"""Independent check of the separate zero-start nonlinear example (index 314).
Single process, standard library, optional companion to rig_audit.py.
"""
from itertools import permutations
from math import cos, sin, tau, fsum
from pathlib import Path
import json
import sys

# Reciprocal units and load indexing are kept explicit. The first coordinate is
# absolute base displacement. All other coordinates are relative to that base.
MATERIALS = ((.50,.10,.54),(.58,.11,.88),(.65,.12,1.44),(.72,.13,.72),(.83,.14,1.20),(.92,.15,1.83))
ORDER=list(permutations(range(6)))[314]
LOAD=(.20,0.,.15,.35,.08,.26)
m,c,k=zip(*(MATERIALS[i] for i in ORDER))
mass=[a+b for a,b in zip(m,LOAD)]
w=1.11
period=tau/w
# Explicit fifth-order Cash-Karp formula.
ROWS=((0,()),
      (1/5,(1/5,)),
      (3/10,(3/40,9/40)),
      (3/5,(3/10,-9/10,6/5)),
      (1,(-11/54,5/2,-70/27,35/27)),
      (7/8,(1631/55296,175/512,575/13824,44275/110592,253/4096)))
OUT=(37/378,0,250/621,125/594,0,512/1771)

def slope(y,phase):
    # State comprises [base, relative1,...,relative6] followed by their rates.
    spring=[(stiff+.35*x*x)*x+damp*v for x,v,stiff,damp in zip(y[1:7],y[8:],k,c)]
    a=(.4*cos(phase)-.18*y[7]-1.25*y[0]+sum(spring))/1.5
    return y[7:]+[a]+[-(f/M+a) for M,f in zip(mass,spring)]

def stage(y,ds,coeffs,h):
    v=y.copy()
    for s,f in zip(ds,coeffs):
        a=h*f
        for j in range(14):
            v[j]+=s[j]*a
    return v

def solve(steps):
    h=period/steps
    y=[0.]*14
    for cycle in range(1,721):
        x0=y
        sample=[]
        for i in range(steps):
            sample.append(y)
            ds=[]
            for c_i,coeffs in ROWS:
                x=stage(y,ds,coeffs,h)
                ds.append(slope(x,tau*(i+c_i)/steps))
            y=stage(y,ds,OUT,h)
        gap=max(abs(b-a) for b,a in zip(y,x0))
        if gap<5e-12:
            break
    else:
        raise ArithmeticError("Full state failed to settle")
    def mean(f):
        return fsum(f(q,tau*j/steps) for j,q in enumerate(sample))/steps
    re=mean(lambda q,t:2*q[0]*cos(t))
    im=mean(lambda q,t:-2*q[0]*sin(t))
    drive=mean(lambda q,t:.4*cos(t)*q[7])
    diss=mean(lambda q,t:.18*q[7]**2+sum(ci*v*v for ci,v in zip(c,q[8:])))
    return {'steps':steps,'cycles':cycle,'period_state_max_abs':gap,
            'response_re':re,'response_im':im,'velocity_drive_power':drive,
            'first_harmonic_power':-.2*w*im,'dissipation':diss}

if __name__=='__main__':
    results=[solve(n) for n in (80,160)]
    sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
    from rockyscience.rig_lab import nonlinear
    power=nonlinear(ORDER)['dissipation']
    fine=results[-1]
    diff=abs(fine['dissipation']-power)
    if max([diff]+[abs(r['dissipation']-r['velocity_drive_power']) for r in results]+
           [abs(fine[key]-results[0][key]) for key in ('response_re','response_im','dissipation')])>=1e-6:
        raise ArithmeticError("Independent integration outside demo tolerance")
    print(json.dumps({'demo_order':ORDER,'checks':results,'c99_dissipation':power,'difference':diff},indent=2))
