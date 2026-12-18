"""Forward response and tangent equations for a dimensionless multilayer slab."""
import math

def simulate(theta, initial, ambient, power, derivatives=True):
    """Sample at steps 3, 9, 18, 27 and 36. The tangent columns are theta then power."""
    for xs,n,a,b in ((theta,14,.01,2.),(initial,10,0.,1.4),(ambient,2,0.,1.4),(power,24,0.,1.)):
        if type(xs) not in (list,tuple) or len(xs)!=n or any(type(x) not in (int,float) or not a<=x<=b for x in xs):
            raise ValueError("Invalid material parameters, thermal boundary or power profile")
    if type(derivatives)!=bool or max(theta[12:])>.15 or theta[9]>.8:
        raise ValueError("Invalid radiation, slope or differentiation flag")
    scale=[1./(1+.08*(i%3)) for i in range(10)]
    channels=(0,0,1,1,1,2,2,2,3,3)
    sizes=(2,3,3,2)
    beta=theta[9]
    def rate(y,J,offset):
        g=[power[offset+c]/sizes[c] for c in channels]
        if derivatives:
            K=[[0.]*38 for _ in range(10)]
            for j,c in enumerate(channels): K[j][14+offset+c]=1./sizes[c]
        for i in range(9):
            u,v=y[i],y[i+1]
            d=(1+.5*beta*(u+v))*(u-v)
            f=theta[i]*d
            g[i]-=f
            g[i+1]+=f
            if derivatives:
                a=theta[i]*(1+beta*u)
                b=theta[i]*(1+beta*v)
                r=[a*s-b*t for s,t in zip(J[i],J[i+1])]
                r[i]+=d
                r[9]+=.5*theta[i]*(u*u-v*v)
                K[i]=[s-e for s,e in zip(K[i],r)]
                K[i+1]=[s+e for s,e in zip(K[i+1],r)]
        for b,i in enumerate((0,9)):
            c=y[i]+.8
            u=ambient[b]+.8
            d=c**4-u**4
            g[i]-=theta[10+b]*(c-u)+theta[12+b]*d
            if derivatives:
                local=theta[10+b]+theta[12+b]*4*c**3
                K[i]=[a-local*v for a,v in zip(K[i],J[i])]
                K[i][10+b]-=c-u
                K[i][12+b]-=d
        return g,K if derivatives else None
    y=initial
    J=[[0.]*38 for _ in range(10)] if derivatives else None
    samples=[]
    jac=[]
    for n in range(36):
        off=(n//6)*4
        g,K=rate(y,J,off)
        mid=[v+.04*c*e for v,c,e in zip(y,scale,g)]
        A=[[s+.04*c*t for s,t in zip(r,h)] for r,c,h in zip(J,scale,K)] if derivatives else None
        g,K=rate(mid,A,off)
        y=[v+.08*c*e for v,c,e in zip(y,scale,g)]
        if derivatives:
            J=[[s+.08*c*t for s,t in zip(r,h)] for r,c,h in zip(J,scale,K)]
        if n+1 in (3,9,18,27,36):
            samples.append(y)
            if derivatives:jac.append(J)
    return samples,jac
