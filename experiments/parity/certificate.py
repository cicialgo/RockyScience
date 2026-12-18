"""Exact generic local-rank certificate for the eight remaining scan geometries.

This evaluates a polynomial witness in a prime field. None of the numbers
here are calibration measurements, physical material constants or model outputs.
"""
from hashlib import sha256
from itertools import combinations, product
from math import isqrt
import json

P = 65521


def check(v):
    if not v:
        raise ArithmeticError("Invalid certificate")


check(all(P % i for i in range(2,isqrt(P)+1)))
ROOT = next(a for a in range(2,P) if pow(a,12,P)==1 and pow(a,6,P)!=1 and pow(a,4,P)!=1)
check((pow(ROOT,4,P)-pow(ROOT,2,P)+1)%P==0)
I = pow(ROOT,3,P)
check(I*I%P==P-1)
SITES = tuple(product(range(4),repeat=2))
MASK = {0,1,5,6,30}


def inputs(n):
    # A single formal specialization of complex object and illumination
    # coefficients. Both real and imaginary parts are independent variables.
    def integer(k):
        return int.from_bytes(sha256(('rank-witness/'+str(k)).encode()).digest(),'big')%P
    a,b = integer(2*n),integer(2*n+1)
    return (a+I*b)%P,(a-I*b)%P


def frame(row,col):
    classes = [(6*(row+a)+col+b,36+j) for j,(a,b) in enumerate(SITES)]
    sites = []
    for u,v in classes:
        x,y = inputs(u)
        f,g = inputs(v)
        sites.append((x*f%P,y*g%P))
    ideal = []
    tangent = []
    for r,s in product(range(6),repeat=2):
        # The unscaled intensity is 36 times the normalized detector output.
        # Conjugate each symbolic factor before its finite-field evaluation.
        pos = [v*pow(ROOT,(-2*(r*a+s*b))%12,P)%P for (a,b),(v,_) in zip(SITES,sites)]
        neg = [v*pow(ROOT,(2*(r*a+s*b))%12,P)%P for (a,b),(_,v) in zip(SITES,sites)]
        y,z = sum(pos)%P,sum(neg)%P
        ideal.append(y*z%P)
        deriv = [0]*104
        for (u,v),a,b in zip(classes,pos,neg):
            deriv[u] = deriv[v] = (a*z+b*y)%P
            deriv[52+u] = deriv[52+v] = I*(a*z-b*y)%P
        tangent.append(deriv)
    check((sum(ideal)-36*sum(u*v for u,v in sites))%P==0)
    # Set h=v=0 at this formal point. Keep both blur derivative columns.
    for k in range(36):
        if k in MASK:
            continue
        r,s = divmod(k,6)
        dh = ideal[6*r+(s+1)%6]+ideal[6*r+(s-1)%6]-2*ideal[k]
        dv = ideal[(k+6)%36]+ideal[(k-6)%36]-2*ideal[k]
        yield tangent[k]+[dh%P,dv%P]


def witness(rows):
    # Choose 101 independent rows and one fixed set of columns. The signed
    # determinant reported below uses the selected rows in pivot order.
    cols = [j for j in range(106) if j not in (0,52,88,91,100)]
    check(len(rows)==186 and all(len(q)==106 for q in rows))
    a = [[r[j] for j in cols] for r in rows]
    det, chosen = 1, list(range(len(a)))
    for j in range(len(cols)):
        k = next(i for i in range(j,len(a)) if a[i][j])
        a[j],a[k] = a[k],a[j]
        chosen[j],chosen[k] = chosen[k],chosen[j]
        pivot = a[j]
        det = det*pivot[j]%P
        inv = pow(pivot[j],-1,P)
        for i in range(j+1,len(a)):
            q = a[i]
            if q[j]:
                ratio = q[j]*inv%P
                for t in range(j,len(cols)):
                    q[t] = (q[t]-ratio*pivot[t])%P
    check(det!=0 and len(set(chosen[:len(cols)]))==len(cols))
    return det


def results():
    frames = {pos:list(frame(*pos)) for pos in product(range(3),repeat=2)}
    tests = []
    for points in combinations(frames,6):
        if not set(product((0,2),repeat=2))<=set(points):
            continue
        if len({(x%2,y%2) for x,y in points})<3:
            continue
        tests.append(witness([r for key in points for r in frames[key]]))
    check(len(tests)==8 and all(tests))
    return dict(prime=P, primitive_twelfth_root=ROOT, rows=186, columns=106,
                nonzero_minor_order=101, determinant_residues=tests)


if __name__=='__main__':
    print(json.dumps(results(),indent=2))
