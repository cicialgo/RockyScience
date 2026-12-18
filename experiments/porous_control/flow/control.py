"""Nonlinear parameter fitting and pressure synthesis for the public synthetic panel."""
import math
from kernel import simulate


def _linear(A,b):
    rows=[list(r)+[v] for r,v in zip(A,b)]
    n=len(rows)
    for j in range(n):
        k=max(range(j,n), key=lambda i: abs(rows[i][j]))
        rows[j],rows[k]=rows[k],rows[j]
        pivot=rows[j]
        if abs(pivot[j])<1e-12:
            raise ArithmeticError("Singular calibration.")
        for i in range(j+1,n):
            t=rows[i][j]/pivot[j]
            if t:
                for k in range(j+1,n+1):
                    rows[i][k]-=t*pivot[k]
    x=[0.]*n
    for j in range(n-1,-1,-1):
        x[j]=(rows[j][-1]-math.fsum(rows[j][k]*x[k] for k in range(j+1,n)))/rows[j][j]
    return x


def _ls(A,b):
    cols=list(zip(*A))
    def inner(x,y):return math.fsum(i*j for i,j in zip(x,y))
    return _linear([[inner(x,y) for y in cols] for x in cols],[inner(x,b) for x in cols])


def _identify(h):
    a=[1.1]*24
    for _ in range(8):
        J=[]
        residual=[]
        for row in h:
            d=row["request"]["scan"]
            p=[1.4+.4*math.cos(math.pi*(j+d)/6)+.2*math.sin(math.pi*(d+1)*(j+1)/11)
               for j in range(24)]
            r=simulate(a,p,(2*d-15)/15,True)
            u,D=r["u"],r["da"]
            for z,j in zip(row["response"]["readings"],range(d%4,24,4)):
                k=(j+1)%24
                residual.append(z-.71*u[j]-.29*u[k])
                J.append([.71*x+.29*y for x,y in zip(D[j],D[k])])
        if max(map(abs,residual))<8e-9:
            break
        delta=_ls(J,residual)
        a=[max(.9,min(1.3,q+t)) for q,t in zip(a,delta)]
        if max(map(abs,delta))<1e-13:
            break
    return a


def _setpoint(a,x,y):
    target=[1+.18*x*math.sin(math.pi*i/6)+.15*y*math.cos(math.pi*i/3) for i in range(12)]
    grouped=[v*(1.1+.36*v) for v in target]
    for _ in range(8):
        r=simulate(a,[v for v in grouped for _ in (0,1)],y,True)
        u,D=r["u"],r["dp"]
        residue=[v-(u[2*i]+u[2*i+1])/2 for i,v in enumerate(target)]
        if max(map(abs,residue))<1e-12:
            break
        J=[[sum(D[2*i+di][2*j+dj] for di in range(2) for dj in range(2))*.5
            for j in range(12)] for i in range(12)]
        grouped=[v+d for v,d in zip(grouped,_linear(J,residue))]
    mix=[[.6 if i==j else .2 if (i-j)%12 in (1,11) else 0. for j in range(12)] for i in range(12)]
    return _linear(mix,grouped)


