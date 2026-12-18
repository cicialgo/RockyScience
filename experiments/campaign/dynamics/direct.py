"""Independent direct dynamics and a complete census of chronological designs.
Run python3 -ISB direct.py. No run directory, grading keys or model records required.
"""
from collections import Counter
from fractions import Fraction as F
from itertools import combinations,permutations,product
from pathlib import Path
import json
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from dynamics import kernel


def direct(m,T,s=0,u=0):
    # Recompute relative times from instantaneous positions at each impact.
    # Reflect velocities about the pair's center-of-mass velocity.
    x=list(map(F,[117+s,386,564,854]))
    v=[F(w+u) for w in (37,-27,19,-32)]
    E=sum(a*w*w for a,w in zip(m,v))
    left=F(T)
    hits=[0]*5
    while left>0:
        speeds=[-v[0]]+[a-b for a,b in zip(v,v[1:])]+[v[3]]
        gaps=[x[0]]+[b-a for a,b in zip(x,x[1:])]+[1000-x[3]]
        assert min(gaps)>=0
        pending=sorted((g/z,j) for j,(g,z) in enumerate(zip(gaps,speeds)) if z>0)
        dt,idx=pending[0]
        assert dt>0 and (len(pending)==1 or pending[1][0]>dt)
        x=[a+w*min(left,dt) for a,w in zip(x,v)]
        if dt>left:break
        left-=dt
        hits[idx]+=1
        if idx in (0,4):v[idx//2+idx//4]*=-1
        else:
            i=idx-1
            center=(m[i]*v[i]+m[idx]*v[idx])/(m[i]+m[idx])
            v[i],v[idx]=2*center-v[i],2*center-v[idx]
    assert all(F(0)<=a<=1000 for a in x) and x==sorted(x)
    assert sum(a*w*w for a,w in zip(m,v))==E
    return x,v,hits


def audit():
    assert __debug__
    menu=[m for h in [5,6] for m in permutations((1,2,3,h))]
    times=range(10,101,5)
    code={}; cells=0
    for m in menu:
        for t in times:
            x,_,_=direct(m,t)
            for e,g in enumerate((x[0],1000-x[3])):
                code[m,t,e]=min(3,g//100)
                assert kernel._col_read(m,t,e)==code[m,t,e]
        for u in [-6,0,6]:
            s=F(-100)
            while s<100:
                z=kernel.simulate(m,112,u,[s.numerator,s.denominator])
                l,h=[F(*p) for p in z['cell']]
                assert l==s<h<=100
                x,v,c=direct(m,112,(l+h)/2,u)
                assert x==[F(*a)+F(*b)*(h-l)/2 for a,b in zip(z['x'],z['dx'])]
                assert v==[F(*p) for p in z['v']] and z['counts']==c
                s=h
                cells+=1
    col={(t,e):[code[m,t,e] for m in menu] for t in times for e in (0,1)}
    dist=Counter(len(set(zip(*(col[q] for q in zip(ts,ends)))))
                 for ts in combinations(times,3) for ends in product(range(2),repeat=3))
    assert max(dist)==40 and sum(dist.values())==7752

    good=0
    for ts in combinations(times,4):
        for ends in product(range(2),repeat=4):
            if len(set(zip(*(col[q] for q in zip(ts,ends)))))==48:good+=1
    assert good==97 and cells==2248 and len(code)==1824
    print("All 1824 bins, 2248 collision cells and 97 of 62016 fixed four-snapshot designs verified.")
if __name__=='__main__':
    if not __debug__:raise RuntimeError("Assertions required.")
    audit()
