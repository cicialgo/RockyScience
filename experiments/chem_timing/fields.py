"""Synthetic force projections and full trajectories of the twelve calibration hypotheses."""
from pathlib import Path
import cmath, itertools, json, math

D=json.loads(Path(__file__).with_name("prior.json").read_bytes())
PAIR=tuple(itertools.combinations(range(4),2))
BOND=(1.12,1.7,1.85)
K=(18.,3.,.7)
def diff(x,y):
    return tuple(a-b for a,b in zip(x,y))


def dot(x,y):
    return sum(a*b for a,b in zip(x,y))


def force(x,w):
    density=[0.]*4
    pairs=[]
    for i,j in PAIR:
        dr=diff(x[i],x[j])
        r=cmath.sqrt(dot(dr,dr))
        g=[cmath.exp(-D["spread"]*(r-c)**2) for c in D["centers"]]
        density[i]+=g[2]
        density[j]+=g[2]
        pairs.append((i,j,r,dr,g))
    out=[[0j]*3 for _ in range(4)]
    for i,j,r,dr,g in pairs:
        s=j-i-1
        dv=K[s]*(r-BOND[s])-12*(.7/r)**12/r
        dg=[-2*D['spread']*(r-c)*t for c,t in zip(D["centers"],g)]
        dv+=dot(w[:4],dg)+2*w[4]*(density[i]+density[j])*dg[2]
        for k,a in enumerate(dr):
            f=-dv*a/r
            out[i][k]+=f
            out[j][k]-=f
    return out


def readout(w):
    def projection(i,j,x):
        e=diff(x[i],x[j])
        fs=force(x,w)
        return dot(diff(fs[i],fs[j]),e).real/(2*math.sqrt(dot(e,e)))
    return [projection(*p) for p in D['probes']]


def trajectory(w,steps,a):
    x,v=D['x'],D['v']
    m=D['mass'][:]
    eps=1e-20
    m[0]*=cmath.exp(a+1j*eps)
    dt=D["dt"]
    def kick(v,f):
        return [[vel+dt*.5*fr/m[i] for vel,fr in zip(v[i],f[i])] for i in range(4)]
    f=force(x,w)
    for _ in range(steps):
        v=kick(v,f)
        x=[[r+dt*u for r,u in zip(row,vs)] for row,vs in zip(x,v)]
        f=force(x,w)
        v=kick(v,f)
    d=diff(x[0],x[3])
    r=cmath.sqrt(dot(d,d))
    return [r.real,(dot(diff(v[0],v[3]),d)/r).real,r.imag/eps]
