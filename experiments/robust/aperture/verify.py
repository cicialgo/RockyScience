"""All mathematical checks use rationals. The floating search is not imported."""
from pathlib import Path
from fractions import Fraction as F
from math import comb
import json

ROOT=Path(__file__).resolve().parent
G=F(38,100)**2
A=F(23,100)
T=F(1,40)

def need(v):
    if not v:raise ArithmeticError("invalid aperture certificate")

def poly(d):
    a,b=[F(1)],[F(0),F(1)]
    for _ in range(d):
        c=[F(0)]+[2*v for v in b]
        for j,t in enumerate(a):c[j]-=t
        a,b=b,c
    return a

def value(p,x):
    s=F(0)
    for a in reversed(p):s=s*x+a
    return s

def certify(q,sign):
    # Check sign * (D q - gamma^2) by exactly subdividing Bernstein control polygons.
    p=[F(0)]*(len(q)+2)
    p[0]=-sign*G
    for j,x in enumerate(q):
        for k,y in enumerate((A*A+G,-2*A,1)):p[j+k]+=sign*x*y
    n=len(p)-1
    power=[sum(2**i*comb(k,i)*(-1)**(k-i)*p[k] for k in range(i,n+1)) for i in range(n+1)]
    c=[sum(power[k]*F(comb(j,k),comb(n,k)) for k in range(j+1)) for j in range(n+1)]
    stack=[(c,0)]
    pieces=0
    while stack:
        a,k=stack.pop()
        if min(a)>=0:
            pieces+=1
            continue
        need(k<24 and a[0]>=0 and a[-1]>=0)
        u,v=[a[0]],[a[-1]]
        for _ in range(n):
            a=[(x+y)/2 for x,y in zip(a,a[1:])]
            u.append(a[0]);v.append(a[-1])
        stack.extend([(u,k+1),(v[::-1],k+1)])
    return pieces

def witness(x,targets,polys):
    n=len(x)
    need(n==len(targets) and len(set(x))==n and all(-1<=v<=1 for v in x))
    rows=[[value(p,v) for v in x]+[w] for p,w in zip(polys,targets)]
    for j in range(n):
        k=next(i for i in range(j,n) if rows[i][j])
        rows[j],rows[k]=rows[k],rows[j]
        rows[j]=[z/rows[j][j] for z in rows[j]]
        for i in range(n):
            if i!=j:rows[i]=[a-rows[i][j]*b for a,b in zip(rows[i],rows[j])]
    weights=[r[-1] for r in rows]
    need(min(weights)>=0 and sum(weights)==1)
    need(all(sum(w*value(p,t) for w,t in zip(weights,x))==target for p,target in zip(polys,targets)))
    return sum(w*G/((u-A)**2+G) for w,u in zip(weights,x))

def main():
    data=json.loads((ROOT/'certificate.json').read_text(),parse_int=F,parse_float=F)
    y=[F(1)]+data['common']
    need(len(y)==13 and max(map(abs,y[1:]))<=T and 2*sum(map(abs,y[1:]))<1)
    results={}
    for k in [6,8,9,10,11,12]:
        d=data['panels'][str(k)]
        lags=sorted([0,1,2,3,4,5,7,k])
        ps=[poly(j) for j in lags]
        pieces=[]
        for side,s in [('low',-1),('high',1)]:
            need(len(d[side])==8)
            q=[F(0)]*(lags[-1]+1)
            for c,p in zip(d[side],ps):
                for j,r in enumerate(p):q[j]+=c*r
            pieces.append(certify(q,s))
        diff=[h-l for h,l in zip(d['high'],d['low'])]
        upper=diff[0]+T*sum(map(abs,diff[1:]))
        lo,hi=[witness(xs,[y[j] for j in lags],ps) for xs in d['atoms']]
        lower=hi-lo
        need(0<lower<=upper<F(6,100))
        results[k]=lower,upper
        # Display outward-rounded decimal enclosures.
        left=lower*10**10
        right=upper*10**10
        print(k,left.numerator//left.denominator,-(-right.numerator//right.denominator),*pieces)
    need(min(l for l,u in results.values())>F(43443,10**6))
    need(results[9][1]<F(43444,10**6))
    need(results[9][1]-results[9][0]<F(1,10**7))
    need(min(l for j,(l,u) in results.items() if j!=9)>results[9][1])
    print("Bounds above in units of 1e-10. Lower bounds at one common transcript and uniform upper bounds verified.")
if __name__=='__main__':main()
