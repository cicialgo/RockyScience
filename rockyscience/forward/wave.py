"""Periodic scalar diffraction through two dispersive phase screens."""
import cmath
import math
import functools

@functools.lru_cache(maxsize=24)
def _step(n,d,k):
    r=range(n)
    col=[sum(cmath.exp(1j*(2*math.pi*l*j/n-d*min(l,n-l)**2/k)) for l in r)/n for j in r]
    return tuple(tuple(col[(i-j)%n] for j in r) for i in r)

def _times(a,x):
    return [sum(u*v for u,v in zip(row,x)) for row in a]

def _combine(a,b):
    bt=list(zip(*b))
    return [[sum(u*v for u,v in zip(row,col)) for col in bt] for row in a]

def _vec(v,n):
    if type(v) not in (tuple,list) or len(v)!=n or any(type(t) not in (int,float) or not abs(t)<1e4 for t in v):
        raise ValueError("Expected a bounded real vector")

def simulate(p,q,x,k,deriv=False,ports=None):
    """Return analyzer-free complex field, optionally with p, q and x Jacobians."""
    n=len(p)
    if not 2<=n<=48 or type(k) not in (int,float) or not 0.5<=k<=2 or type(deriv)!=bool:
        raise ValueError("Invalid size, k or derivative flag")
    for v in p,q,x:_vec(v,n)
    if ports is None:ports=range(n)
    elif type(ports) not in (tuple,list) or len(ports)>n or any(type(j)!=int or not 0<=j<n for j in ports):
        raise ValueError("Invalid port selection")
    a,b,c=(_step(n,d,k) for d in (0.13,0.21,0.17))
    e=[cmath.exp(1j*t) for t in x]
    f=[cmath.exp(1j*k*t) for t in p]
    g=[cmath.exp(1j*k*t) for t in q]
    u=[t*s for t,s in zip(f,_times(a,e))]
    v=[t*s for t,s in zip(g,_times(b,u))]
    m=[c[j] for j in ports]
    y=_times(m,v)
    if not deriv:return y
    dq=[[1j*k*t*s for t,s in zip(row,v)] for row in m]
    m=_combine([[t*s for t,s in zip(row,g)] for row in m],b)
    dp=[[1j*k*t*s for t,s in zip(row,u)] for row in m]
    m=_combine([[t*s for t,s in zip(row,f)] for row in m],a)
    dx=[[1j*t*s for t,s in zip(row,e)] for row in m]
    return y,dp,dq,dx
