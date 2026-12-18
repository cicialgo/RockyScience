"""Construct rational candidates for an active spectral inverse problem. No measured data."""
import math
import itertools
import json
from fractions import Fraction as F
from functools import lru_cache
from pathlib import Path

def grid(n):
    return [round(math.cos(math.pi*j/n),12) for j in range(n+1)]

def features(x,panel):
    a,b=1,x
    out=[1]
    for j in range(1,max(panel)+1):
        a,b=b,2*x*b-a
        if j in panel:out.append(a)
    return out

def signal(x):
    return .38**2/((x-.23)**2+.38**2)

def transpose(A):
    return list(map(list,zip(*A)))

def linear(A,b):
    n=len(A)
    M=[list(r)+[v] for r,v in zip(A,b)]
    for j in range(n):
        k=max(range(j,n),key=lambda k:abs(M[k][j]))
        M[j],M[k]=M[k],M[j]
        pivot=M[j][j]
        M[j]=[e/pivot for e in M[j]]
        for k in range(n):
            if j!=k:
                m=M[k][j]
                M[k]=[u-m*v for u,v in zip(M[k],M[j])]
    return [r[-1] for r in M]

def simplex(A,b,c):
    # max c.x, Ax=b, x>=0 on a grid. Artificial starting basis.
    n=len(A)
    m=len(c)
    r=[s[:]+[float(i==j) for j in range(n)]+[v] for i,(s,v) in enumerate(zip(A,b))]
    basis=list(range(m,m+n))
    def pivot(k,i):
        old=r[k]
        base=[a/old[i] for a in old]
        for j,row in enumerate(r):
            if j!=k:
                f=row[i]
                if f:r[j]=[u-f*v for u,v in zip(row,base)]
        r[k]=base
        basis[k]=i
    for phase in [0,1]:
        costs=([0.]*m+[-1.]*n) if not phase else c+[0.]*n
        size=m
        reduced=costs[:size]
        for row,i in zip(r,basis):
            if costs[i]:reduced=[x-costs[i]*a for x,a in zip(reduced,row)]
        for t in range(2000):
            v=max(reduced)
            if v<1e-10:break
            i=reduced.index(v)
            k=min((j for j in range(n) if r[j][i]>1e-10),key=lambda j:(max(0,r[j][-1])/r[j][i],basis[j]))
            pivot(k,i)
            reduced=[u-v*w for u,w in zip(reduced,r[k])]
        else:raise ValueError("iterations")
        if any(i>=m for i in basis):raise ArithmeticError("unresolved artificial variable")
    return basis,[row[-1] for row in r],linear([[row[i] for row in A] for i in basis],[c[i] for i in basis])

def single(panel,y,sign,n=400):
    x=grid(n)
    A=transpose([features(q,panel) for q in x])
    b=[1.]+y
    for j,p in enumerate(b):
        if p<0:
            A[j]=[-v for v in A[j]]
            b[j]=-p
    c=[sign*signal(q) for q in x]
    indices,w,q=simplex(A,b,c)
    co=[sign*t*(-1 if p<0 else 1) for p,t in zip([1.]+y,q)]
    return sum(a*c[i] for a,i in zip(w,indices)),[x[i] for i in indices],co

def joint(panel,n=350):
    x=grid(n)
    r=len(x)
    a=transpose([features(q,panel) for q in x])
    v=[signal(q) for q in x]
    # equal moments and both signed upper inequalities on positive distribution
    z=[0.]*r
    A=[a[0]+z,z+a[0]]
    A+=[row+[-t for t in row] for row in a[1:]]
    A+=[row+z for row in a[1:]]+[[-t for t in row]+z for row in a[1:]]
    A=[row+[float(k==j-9) for k in range(14)] for j,row in enumerate(A)]
    b=[1.,1.]+[0.]*7+[.025]*14
    c=v+[-t for t in v]+[0.]*14
    indices,w,q=simplex(A,b,c)
    y=[sum(weight*row[j] for j,weight in zip(indices,w) if j<r) for row in a[1:]]
    return sum(c[j]*weight for j,weight in zip(indices,w)),y,q

if __name__=='__main__':
    for k in (6,8,9,10,11,12):
        panel=sorted([1,2,3,4,5,7,k])
        score,y,q=joint(panel)
        print(k,score,y,flush=True)
