"""Public orthotropic phase paths and surrogate acquisition diagnostics."""
import math
from functools import lru_cache


def _pa_scan(d):
    if type(d) is not int or d < 0 or d >= 32:
        raise ValueError("Expected an integer scan ID from 0 to 31.")
    return d


def _pa_vector(v):
    if type(v) not in (list, tuple) or len(v)!=16 or any(
            type(x) not in (int, float) or not 3<=x<=5 for x in v):
        raise ValueError("Expected 16 elastic constants in [3,5].")
    return v


def _pa_ray(start, stop):
    x,y=start
    u,v=stop
    dx,dy=u-x,v-y
    length=math.hypot(dx,dy)
    cuts={0.,1.}
    for a,b in ((x,dx),(y,dy)):
        if b:
            cuts.update((edge-a)/b for edge in (4,8,12) if 0<(edge-a)/b<1)
    cuts=sorted(cuts)
    pieces=[]
    for a,b in zip(cuts,cuts[1:]):
        t=(a+b)*.5
        cell=4*int((y+t*dy)//4)+int((x+t*dx)//4)
        pieces.append((cell,(b-a)*length/16))
    return (dx/length)**2,(dy/length)**2,pieces


@lru_cache(maxsize=32)
def _pa_fan(d):
    edge=d//4%4
    a=2+4*(d%4)
    def point(r,t):
        if edge>=2:
            r=16-r
        return (t,r) if edge%2 else (r,t)
    return [_pa_ray(point(0,a),point(16,4.5+j)) for j in range(8)]


def _pa_response(xx,yy,ray,sign,deriv):
    x,y,path=ray
    t=0.
    if deriv:
        row=[0.]*32
    for j,dist in path:
        a,b=x*xx[j]+y,y*yy[j]+x
        gap=math.sqrt((a-b)**2+4*2.12**2*x*y)
        eigen=.5*(a+b+sign*gap)
        tau=dist/math.sqrt(eigen)
        t+=tau
        if deriv:
            r=sign*(a-b)/gap
            row[j]-=.25*tau*x*(1+r)/eigen
            row[j+16]-=.25*tau*y*(1-r)/eigen
    return (t,row) if deriv else t


def simulate(xx,yy,d,deriv=False):
    xx,yy=_pa_vector(xx),_pa_vector(yy)
    _pa_scan(d)
    if type(deriv) is not bool:
        raise ValueError("Expected a boolean derivative flag.")
    rows=[_pa_response(xx,yy,ray,1 if d<16 else -1,deriv) for ray in _pa_fan(d)]
    return {"times":[v for v,r in rows],"jac":[r for v,r in rows]} if deriv else {"times":rows}


@lru_cache(maxsize=32)
def _pa_gram(d):
    jac=[_pa_response([4.]*16,[3.7]*16,ray,1 if d<16 else -1,True)[1] for ray in _pa_fan(d)]
    def project(column):
        mean=sum(column)/8
        drift=sum((j-3.5)*v for j,v in enumerate(column))/42
        return tuple(v-mean-(j-3.5)*drift for j,v in enumerate(column))
    columns=[project(c) for c in zip(*jac)]
    return [[sum(x*y for x,y in zip(a,b)) for b in columns] for a in columns]


def _pa_metrics(gram):
    """Diagonally pivoted square root and inverse diagonal for the nominal information."""
    a=[row[:] for row in gram]
    largest=max(a[j][j] for j in range(32))
    pivots=[]
    for k in range(32):
        p=max(range(k,32),key=lambda j:a[j][j])
        if a[p][p]<=max(1e-18,largest*1e-12):
            break
        if p!=k:
            a[k],a[p]=a[p],a[k]
            for row in a:
                row[k],row[p]=row[p],row[k]
        pivot=math.sqrt(a[k][k])
        pivots.append(pivot)
        a[k][k]=pivot
        for i in range(k+1,32):
            row=a[i]
            row[k]/=pivot
            for j in range(k+1,i+1):
                row[j]-=row[k]*a[j][k]
                a[j][i]=row[j]
    n=len(pivots)
    out={"rank":n,"nullity":32-n,"min_pivot":min(pivots,default=0.),"peak_gain":None}
    if n==32:
        inv=[]
        for i in range(32):
            v=[0.]*32
            for j in range(i,32):
                v[j]=((j==i)-sum(a[j][k]*v[k] for k in range(i,j)))/a[j][j]
            inv.append(math.sqrt(sum(x*x for x in v)))
        out["peak_gain"]=max(inv)
    return out


def preview(queries):
    if type(queries) is not list or len(queries)>6 or any(
            type(q) is not dict or q.keys()!={"scan"} for q in queries):
        raise ValueError("Use a list of up to six scan requests.")
    ids=[_pa_scan(q["scan"]) for q in queries]
    if len(set(ids))!=len(ids):
        raise ValueError("Duplicate scan.")
    mats=[_pa_gram(d) for d in ids]
    return _pa_metrics([[sum(m[i][j] for m in mats) for j in range(32)] for i in range(32)])
