"""Independent standard-library demonstration. No imports from the challenge or solver."""
from functools import lru_cache
from itertools import combinations
from math import comb, pi, exp, cos, sin, sqrt, fsum
from collections import Counter
import json

RATES=(.19,.27,.36)
POSITIONS=(None,-.96,-.59,-.23,.15,.52,.91)


def dot(u,v):
    return fsum(p*q for p,q in zip(u,v))


@lru_cache(None)
def rows(f,t,w,centers):
    # Independent scalar summation by patch, using latitude and longitude in turns.
    impact=.36*cos(pi*t/16)
    limb=.65-.0007*(w-490)
    contrast=(exp(14387769/(w*5700))-1)/(exp(14387769/(w*4100))-1)
    result=[[0.]*25 for z in centers]
    for cell in range(24):
        latitude,longitude=divmod(cell,8)
        for ix in range(4):
            y=(4*latitude+ix+.5)/6-1
            for iy in range(6):
                angle=2*pi*((6*longitude+iy+.5)/48+t*f)
                x,mu=(g(angle)*sqrt(1-y**2) for g in (sin,cos))
                if mu<=1.e-12:continue
                amount=mu*(1+limb*(mu-1))/(144*(1-limb/3))
                for j,z in enumerate(centers):
                    if z is not None and (x-z)**2+(y-impact)**2<=.42**2:continue
                    result[j][0]+=amount
                    result[j][cell+1]+=amount*(contrast-1)
    return result


def matrix(f,plan):
    a=[]
    for j,t in enumerate(plan):
        w=790 if j%2 else 490
        a.extend([r[1:]+[int(w==490),int(w==790)] for r in rows(f,t,w,POSITIONS)])
    return a


def rank(A):
    m=[r[:] for r in A]
    n=0
    for j in range(len(m[0])):
        i=max(range(n,len(m)),key=lambda k:abs(m[k][j]))
        if abs(m[i][j]) < 1.e-9:continue
        m[i],m[n]=m[n],m[i]
        v=m[n]
        for u in m[n+1:]:
            if u[j]:
                k=u[j]/v[j]
                for l in range(j+1,len(v)):u[l]-=k*v[l]
        n+=1
    return n


def residual(y,basis):
    for _ in range(2):
        for row in basis:
            alpha=dot(y,row)
            y=[z-alpha*s for z,s in zip(y,row)]
    return y


def witness(f):
    # Every early exposure has the same eight southern coefficients at all seven positions.
    early=matrix(f,range(6))
    basis=[]
    for j in range(0,42,7):
        if not all(row[:8]==early[j][:8] for row in early[j:j+7]):
            raise ValueError("Unexpected southern occultation.")
        y=residual(early[j][:8],basis)
        norm=sqrt(dot(y,y))
        if norm>1.e-12:basis.append([s/norm for s in y])
    curves=[rows(f,t,625,(None,.12)) for t in range(16,24)]
    center=[1.]+[.5]*24
    def depth(row,x):
        return 1-dot(row[1],x)/dot(row[0],x)
    best=None
    for clear,transit in curves:
        H,E=dot(clear,center),dot(transit,center)
        grad=[(E*a-H*b)/(H*H) for a,b in zip(clear[1:9],transit[1:9])]
        w=residual(grad,basis)
        scale=max(map(abs,w))
        if scale<1.e-12:continue
        d=[.49*t/scale for t in w]
        first=[1.]+[.5+t for t in d]+[.5]*16
        second=[1.]+[.5-t for t in d]+[.5]*16
        widths=[abs(depth(p,first)-depth(p,second)) for p in curves]
        best=max(best or (0.,0.,[]),(sum(widths)/8,max(widths),d))
    avg,peak,d=best
    delta=d+[0.]*18
    gap=max(2*abs(dot(z,delta)) for z in early)
    if gap>1.e-12:raise ArithmeticError("Inconsistent flag")
    coded=[]
    for sign in (-1.,1.):
        star=[1.]+[.5+sign*z for z in d]+[.5]*16
        channel=[dot(row,star) for t in range(6) for row in
                 rows(f,t,790 if t%2 else 490,POSITIONS)]
        coded.append([round(z/.0002) for z in channel])
    if len(coded[0])!=42 or coded[0]!=coded[1]:
        raise ArithmeticError("Unequal quantized observations")
    return dict(south_rows_rank=len(basis),matched_codes=42,max_calibration_difference=gap,
                mean_depth_separation=avg,max_depth_separation=peak)


def run():
    panel=[]
    for f in RATES:
        groups={k:Counter() for k in range(4)}
        for positions in combinations(range(12),6):
            late=sum(t>=9 for t in positions)
            pivot=rank(matrix(f,positions))
            if positions[-1]<8 and pivot>22:raise ArithmeticError("Early rank violation")
            groups[late][pivot]+=1
        if sum(sum(v.values()) for v in groups.values())!=924:raise ArithmeticError("Coverage")
        panel.append(dict(rate=f,example=witness(f),rank_counts_by_number_after_orbit_8=groups,
                          full_rank=sum(v[26] for v in groups.values())))
    return dict(schedule_sets=comb(24,6),one_hemisphere_lower_bound=comb(16,6)+comb(6,6),
                alternating_band_schedules=comb(12,6),rotation_panel=panel)


if __name__=="__main__":
    print(json.dumps(run(),indent=2,sort_keys=True,allow_nan=False))
