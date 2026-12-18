"""Upper bound and witness for a real two-mode quadratic design."""
import math
def _solve(a,b):
    n=len(a)
    for i,row in enumerate(a):
        if row[i]<=0:raise ValueError("nonpositive pivot")
        for j in range(i+1,n):
            m=a[j]
            t=m[i]/row[i]
            for k in range(i+1,n):m[k]-=t*row[k]
            b[j]-=t*b[i]
    for i in range(n-1,-1,-1):
        b[i]=(b[i]-sum(a[i][k]*b[k] for k in range(i+1,n)))/a[i][i]
    return b

def _mv(a,x):
    return [sum(t*y for t,y in zip(r,x)) for r in a]
def _dot(x,y):return sum(a*b for a,b in zip(x,y))
def _ray(a,x):return _dot(x,_mv(a,x))
def _largest(a):
    # Cyclic orthogonal diagonalization, storing eigenvectors by row.
    n=len(a)
    a=[r[:] for r in a]
    v=[[float(i==j) for j in range(n)] for i in range(n)]
    for sweep in range(30):
        done=True
        for i in range(n):
            for j in range(i):
                p,q,h=a[i][i],a[j][j],a[i][j]
                if abs(h)<1e-17:continue
                done=False
                t=(q-p)/(2*h)
                t=math.copysign(1,t)/(abs(t)+math.hypot(1,t))
                c=1/math.sqrt(1+t*t)
                s=t*c
                for k in range(n):
                    if k!=i and k!=j:
                        r,l=a[i][k],a[j][k]
                        a[i][k]=a[k][i]=c*r-s*l
                        a[j][k]=a[k][j]=s*r+c*l
                    r,l=v[i][k],v[j][k]
                    v[i][k]=c*r-s*l
                    v[j][k]=s*r+c*l
                a[i][i],a[j][j]=p-t*h,q+t*h
                a[i][j]=a[j][i]=0.
        if done:break
    k=max(range(n),key=lambda i:a[i][i])
    return v[k],a[k][k]

def optimum(a,b):
    # Any convex combination dominates the smaller heat at each unit vector.
    lo,hi=0.,1.
    best=-1.
    for it in range(44):
        t=(lo+hi)/2
        c=[[t*u+(1-t)*v for u,v in zip(r,s)] for r,s in zip(a,b)]
        x,upper=_largest(c)
        pa,pb=_ray(a,x),_ray(b,x)
        if min(pa,pb)>best:
            best=min(pa,pb)
            d=x
        if pa>pb:hi=t
        else:lo=t
    # Independently verify positive definiteness of a shifted matrix.
    upper+=1e-13
    _solve([[upper*(i==j)-u for j,u in enumerate(row)] for i,row in enumerate(c)],[0.]*16)
    if not best>upper*(1-1e-7):raise ArithmeticError("loose upper bound")
    return d,[_ray(a,d),_ray(b,d)],upper

