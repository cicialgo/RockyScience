"""Forward steady Brinkman–Forchheimer ring and two tangent maps. No data inputs."""
import math


def _pf_vector(v,lo,hi):
    if type(v) not in (list,tuple) or len(v)!=24 or any(
            type(x) not in (int,float) or not lo<=x<=hi for x in v):
        raise ValueError("Expected 24 bounded real numbers.")
    return list(map(float,v))


def _pf_inverse(diag):
    # Reconnect the two endpoints by a rank-one update to an open tridiagonal system.
    d=diag[:]
    d[0]-=.45
    d[-1]-=.45
    mult=[]
    for i in range(1,24):
        mult.append(.45/d[i-1])
        d[i]-=.45*mult[-1]
    def solve(rhs):
        out=list(rhs)
        for i in range(1,24):
            out[i]+=mult[i-1]*out[i-1]
        out[-1]/=d[-1]
        for i in range(22,-1,-1):
            out[i]=(out[i]+.45*out[i+1])/d[i]
        return out
    edge=solve([1.]+[0.]*22+[-1.])
    gain=.45/(1+.45*(edge[0]-edge[-1]))
    def inverse(rhs):
        x=solve(rhs)
        scale=gain*(x[0]-x[-1])
        return [a-scale*b for a,b in zip(x,edge)]
    return inverse


def simulate(a,pressure,y=0.0,deriv=False):
    a=_pf_vector(a,.5,1.8)
    p=_pf_vector(pressure,-12.,12.)
    if type(y) not in (int,float) or not -1<=y<=1 or type(deriv) is not bool:
        raise ValueError("Expected y in [-1,1] and a boolean sensitivity flag.")
    factor=[1+.15*y*math.cos(j*math.pi/4) for j in range(24)]
    visc=[x*z for x,z in zip(a,factor)]
    quad=[.36+.12*math.sin(j*math.pi/6) for j in range(24)]
    u=[0.]*24
    for _ in range(24):
        rhs=[p[j]-(visc[j]+quad[j]*abs(v))*v-.45*(2*v-u[j-1]-u[(j+1)%24])
             for j,v in enumerate(u)]
        if max(map(abs,rhs))<=2e-13:
            break
        inv=_pf_inverse([c+.9+2*b*abs(v) for c,b,v in zip(visc,quad,u)])
        u=[v+dv for v,dv in zip(u,inv(rhs))]
    else:
        raise ArithmeticError("Steady residual unresolved.")
    result={"u":u}
    if deriv:
        inv=_pf_inverse([c+.9+2*b*abs(v) for c,b,v in zip(visc,quad,u)])
        # Pressure Jacobian is symmetric.
        dp=[inv([float(j==k) for j in range(24)]) for k in range(24)]
        result.update(dp=dp,da=[[-x*f*v for x,f,v in zip(row,factor,u)] for row in dp])
    return result
