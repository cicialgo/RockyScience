"""Finite-temperature response of an XXZ ring. Public operators only."""
import cmath
import math
from functools import lru_cache


def _pq_eigh(A):
    """Unitary cyclic Jacobi for small Hermitian blocks. Eigenvectors are columns."""
    n=len(A)
    d=[A[i][i].real for i in range(n)]
    v=[[complex(i==j) for j in range(n)] for i in range(n)]
    a=[r[:] for r in A]
    for sweep in range(48):
        changed=False
        for i in range(n):
            for j in range(i+1,n):
                z=a[i][j]
                mag=abs(z)
                if mag<2.e-15:continue
                changed=True
                delta=(d[j]-d[i])*.5
                t=mag/(delta+math.copysign(math.hypot(delta,mag),delta))
                c=1/math.sqrt(1+t*t)
                s=z*(c*t/mag)
                r=s.conjugate()
                d[i]-=t*mag
                d[j]+=t*mag
                a[i][j]=a[j][i]=0j
                for k in range(n):
                    x,y=v[k][i],v[k][j]
                    v[k][i],v[k][j]=c*x-r*y,s*x+c*y
                    if k!=i and k!=j:
                        x,y=a[k][i],a[k][j]
                        a[k][i],a[k][j]=c*x-r*y,s*x+c*y
                        a[i][k]=a[k][i].conjugate()
                        a[j][k]=a[k][j].conjugate()
        if not changed:return d,v
    raise ArithmeticError("Jacobi convergence")


def _pq_transform(V,A,U):
    """V dagger A U"""
    W=[[sum(x*y for x,y in zip(r,c)) for c in zip(*U)] for r in A]
    return [[sum(x.conjugate()*y for x,y in zip(r,c)) for c in zip(*W)] for r in zip(*V)]


@lru_cache(64)
def _pq_blocks(J,delta,phi,bias):
    n=len(J)
    phase=cmath.exp(1j*phi/n)
    blocks=[]
    for m in range(n+1):
        basis=[w for w in range(1<<n) if bin(w).count("1")==m]
        index={w:j for j,w in enumerate(basis)}
        H,P,D=([ [0j]*len(basis) for w in basis ] for _ in range(3))
        for col,w in enumerate(basis):
            z=[((w>>j)&1)-.5 for j in range(n)]
            H[col][col]=-sum(g*x for g,x in zip(bias,z))
            for j,b in enumerate(J):
                k=(j+1)%n
                H[col][col]+=b*delta*z[j]*z[k]
                if z[j]<z[k]:
                    row=index[w^(1<<j)^(1<<k)]
                    y=.5*b*phase
                    for B,f in [(H,y),(P,1j*y/n),(D,-y/(n*n))]:
                        B[row][col]=f
                        B[col][row]=f.conjugate()
        E,V=_pq_eigh(H)
        blocks.append((basis,E,V,_pq_transform(V,P,V),_pq_transform(V,D,V)))
    return blocks


@lru_cache(128)
def _pq_lines(J,delta,phi,bias,q):
    blocks=_pq_blocks(J,delta,phi,bias)
    n=len(J)
    coeff=[cmath.exp((2j*math.pi*q*j)/n)/math.sqrt(n) for j in range(n)]
    table=[]
    for m,(lower,upper) in enumerate(zip(blocks,blocks[1:])):
        b,e,v,_,_=lower
        c,d,u,_,_=upper
        op=[[0j]*len(b) for _ in c]
        for col,w in enumerate(b):
            for j in range(n):
                if not w&(1<<j):op[c.index(w|(1<<j))][col]=coeff[j]
        t=_pq_transform(u,op,v)
        for i,row in enumerate(t):
            for j,x in enumerate(row):table.append((m,j,d[i]-e[j],abs(x)**2))
    return table


def _pq_real(x,lo,hi):
    return type(x) in (int,float) and lo<=x<=hi


def simulate(J,delta,phi,bias,T,h,q,omega,gamma=.15):
    """Thermal broadened spin raising spectrum and flux derivatives."""
    if (type(J) not in (list,tuple) or not 3<=len(J)<=6 or
        type(bias) not in (list,tuple) or len(bias)!=len(J) or
        any(not _pq_real(x,-4,4) for x in [*J,*bias,delta,h]) or
        not _pq_real(T,.01,10) or not _pq_real(phi,-12,12) or
        type(q) is not int or not 0<=q<len(J) or
        type(omega) not in (list,tuple) or len(omega)>64 or
        any(not _pq_real(x,-20,20) for x in omega) or not _pq_real(gamma,.001,5)):
        raise ValueError("Invalid XXZ ring parameters.")
    args=(tuple(J),delta,phi,tuple(bias))
    bs=_pq_blocks(*args)
    E=[[x-h*(m-len(J)*.5) for x in b[1]] for m,b in enumerate(bs)]
    shift=min(map(min,E))
    weights=[[math.exp((shift-x)/T) for x in row] for row in E]
    Z=sum(map(sum,weights))
    p=[[w/Z for w in row] for row in weights]
    first=curvature=heat=energy=0.
    for m,(_,e,_,A,B) in enumerate(bs):
        for i,pi in enumerate(p[m]):
            energy+=pi*E[m][i]
            heat+=pi*E[m][i]**2
            first+=pi*A[i][i].real
            curvature+=pi*B[i][i].real
            for j,pj in enumerate(p[m]):
                gap=e[i]-e[j]
                div=(pi-pj)/gap if abs(gap)>1e-7*T else -.5*(pi+pj)/T
                curvature+=div*abs(A[i][j])**2
    lines=[(gap-h,amp*p[m][j]) for m,j,gap,amp in _pq_lines(*args,q)] if omega else []
    spectra=[sum(y*gamma/(math.pi*((x-w)**2+gamma**2)) for x,y in lines) for w in omega]
    return dict(spectrum=spectra,free=shift-T*math.log(Z),heat=(heat-energy**2)/T**2,
                entropy=(energy-shift)/T+math.log(Z),
                current=-first,curvature=curvature+first**2/T)


def _pq_model(k):
    if type(k) is not int or not 0<=k<32:raise ValueError("Model must be 0 to 31.")
    J=[1.]*5
    J[k%4]=.48
    J[(k%4+2)%5]=1.48
    return J,(.77,1.29)[(k//4)%2],(-1.13,-.38,.38,1.13)[k//8],[0.,0.,.28,0.,0.]


def _pq_request(q):
    if (type(q) is not dict or set(q)!={"q","band"} or
        type(q["q"]) is not int or type(q["band"]) is not int
        or not 0<=q["q"]<=4 or not 0<=q["band"]<=4):
        raise ValueError("Use integer q and band in 0..4.")
    return q["q"],q["band"]


@lru_cache(160)
def _pq_record(k,q):
    return tuple(simulate(*_pq_model(k),.34,.43,q,[.20+.40*r for r in range(5)])["spectrum"])


def _pq_code(k,q,j):
    return min(31,math.floor(8*math.log1p(12*_pq_record(k,q)[j])))


def preview(queries):
    if type(queries) is not list or len(queries)>6:raise ValueError("Up to six settings.")
    scans=[_pq_request(x) for x in queries]
    if len(set(scans))!=len(scans):raise ValueError("No repeats.")
    signatures=[tuple(_pq_code(k,q,j) for q,j in scans) for k in range(32)]
    min_distance=min(sum(x!=y for x,y in zip(s,t)) for i,s in enumerate(signatures)
                     for t in signatures[:i])
    return {"minimum_hamming_distance":min_distance,"distinct_signatures":len(set(signatures))}
