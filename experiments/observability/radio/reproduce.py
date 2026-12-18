"""Exact schedule counts, plus a public synthetic radio-interferometry alias example."""
from collections import Counter
from itertools import combinations, product
from math import comb, cos, exp, fsum, log, pi, sin, sqrt
import cmath
import json

NU = tuple(range(-4,5))
TURNS = 6
TYPES = ('CP','CX','SP','SX')
STATIONS = (0j,1.3-.25j,.42+1.1j,-1.2+.54j,-.45-1.55j)
DIRECTIONS = ((-.22,.15),(.07,.23),(.24,-.04),(-.14,-.21))
# A deliberately aliased teaching geometry. No calibration data are used.
DEMO = (('CP',-3,3),('CP',4,1),('CX',-1,2),('SP',2,0),('SX',-2,2),('SX',2,4))


def check(ok, what):
    if not ok:
        raise ArithmeticError(what)


def formula():
    # Selecting two distinct bands with one turn each.
    pair = comb(len(NU),2)*TURNS**2
    single = len(NU)*TURNS
    a = pair*single**2*pair
    b = len(NU)*(len(NU)-1)*TURNS**2*pair**2
    return a,b


def count():
    # Enumerate sets of occupied bands. The multiplicities count all turn choices,
    # including several turns of a single band and all possible block allocations.
    # At least one occupied band per kind and two SX bands imply five occupied
    # (kind,band) cells. With six visits there are only five or six occupied cells.
    occupied = Counter()
    survivors = Counter()
    gap = Counter()
    for size in product((1,2,3),repeat=4):
        if sum(size)>6 or size[-1]<2:
            continue
        lists = [tuple(combinations(NU,k)) for k in size]
        factor = TURNS**6 if sum(size)==6 else 5*comb(TURNS,2)*TURNS**4
        for cp,cx,sp,sx in product(*lists):
            occupied[sum(size)] += factor
            if len(set(cp+cx))<2 or max(len(cp),len(sp))<2:
                continue
            check(len(sx)==2,"SX count")
            survivors[size] += factor
            gap[sx[1]-sx[0]] += factor
    a,b = formula()
    check(survivors=={(2,1,1,2):a,(1,1,2,2):b},"schedule count")
    check(all(gap[k]*36==(a+b)*(9-k) for k in range(1,9)),"spacing distribution")
    total = comb(4*len(NU)*TURNS,6)
    return dict(all_six_sets=total, minimum_band_coverage_only=sum(occupied.values()),
                necessary_type_A=a, necessary_type_B=b,
                rank_candidates=a+b, rank_candidate_fraction=(a+b)/total,
                by_spacing=dict(sorted(gap.items())), spacing_at_least_three=sum(gap[k] for k in range(3,9)),
                robust_to_this_alias=gap[1], robust_fraction=gap[1]/total)


def synthetic():
    # One smooth deterministic public field, independent of any experiment key.
    x = [.05*cos(j+.2) for j in range(10)] + [.18*sin(2*j+.6) for j in range(10)]
    x += [.1*cos(1.35*j) for j in range(9)] + [.3*sin(j+.8) for j in range(4)]
    for j,(u,v) in enumerate(DIRECTIONS):
        x += [u+.002*cos(j),v-.005*sin(2*j),-.23+.08*j,-.85+.29*j,
              -.09+.047*j,.18+.019*j,-.4+.5*j,-.8+.36*j]
    return x


def camera(x,block,deriv=True):
    kind,n,turn=block
    freq=sqrt(12/(12+n))
    ell=log(freq)
    phi=[0.]+x[20:29]
    delays=[0.]+x[29:33]
    gains=[cmath.rect(exp(x[k])*freq**x[10+k],phi[k]+delays[k//2]*(freq-1)) for k in range(10)]
    vis=[]
    J=[]
    for a in range(5):
        b=(a+1)%5
        uv=(STATIONS[a]-STATIONS[b])*cmath.exp(1j*turn*pi/8)
        for hand in (0,1):
            side=1-2*hand
            j,k=2*a+hand,2*b+(1-hand if kind[1]=='X' else hand)
            product_gain=gains[j]*gains[k].conjugate()
            gradient=[0j]*65
            if kind[0]=='C':
                corr=product_gain*(.25 if kind[1]=='X' else 1)
            else:
                corr=0j
                for start in range(33,65,8):
                    u,v,L,alpha,V,p,chi,rho=x[start:start+8]
                    flux=cmath.rect(exp(L)*freq**alpha,-2*pi*freq*(complex(u,v)*uv.conjugate()).real)
                    pol=cmath.rect(p,chi+2*n*rho)
                    S=((1+V,pol),(pol.conjugate(),1-V))
                    term=flux*S[j%2][k%2]*product_gain
                    corr+=term
                    if deriv:
                        gradient[start:start+4]=[term*(-2j*pi*freq*t) for t in (uv.real,uv.imag)]+[term,term*ell]
                        if kind[1]=='X':
                            gradient[start+5:start+8]=[term/p,term*side*1j,term*side*2j*n]
                        else:
                            gradient[start+4]=side*flux*product_gain
            vis.append(corr)
            if deriv:
                for index,sgn in [(j,1),(k,-1)]:
                    gradient[index]=corr
                    gradient[10+index]=ell*corr
                    if index:gradient[19+index]=sgn*1j*corr
                    if index//2:gradient[28+index//2]=sgn*1j*(freq-1)*corr
                J.extend(([z.real for z in gradient],[z.imag for z in gradient]))
    return vis,J


def rank(matrix,tol):
    # Column pivoting by remaining Euclidean norm, with a second projection.
    basis=[]
    pending=[list(v) for v in zip(*matrix)]
    while pending:
        norms=[sqrt(fsum(y*y for y in col)) for col in pending]
        i=max(range(len(norms)),key=norms.__getitem__)
        if norms[i]<=tol:
            break
        q=[y/norms[i] for y in pending.pop(i)]
        basis.append(q)
        for j,col in enumerate(pending):
            for _ in range(2):
                z=fsum(a*b for a,b in zip(q,col))
                col=[a-z*b for a,b in zip(col,q)]
            pending[j]=col
    return len(basis)


def response(x):
    frames=[camera(x,q) for q in DEMO]
    return [z for row,_ in frames for z in row], [r for _,rows in frames for r in rows]


def derivative_check(x,J):
    # A real centered difference at two step sizes checks all 120 by 65 entries.
    worst=0.
    for j,derivative in enumerate(zip(*J)):
        def values(t):
            y=x[:]
            y[j]+=t
            return [v for q in DEMO for z in camera(y,q,False)[0] for v in (z.real,z.imag)]
        h=1.e-4
        errors=[abs((a-b+8*(d-c))/(6*h)-target)
                for a,b,c,d,target in zip(values(-h),values(h),values(-h/2),values(h/2),derivative)]
        worst=max(worst,max(errors))
    check(worst<1.e-8,"derivative mismatch")
    return worst


def change(x,mask):
    first,second=DEMO[-2][1],DEMO[-1][1]
    new=x[:]
    for j in range(4):
        if mask & (1<<j):
            offset=33+8*j
            delta=pi/(second-first)*(1 if x[offset+7]<0 else -1)
            new[offset+7]+=delta
            new[offset+6]=(x[offset+6]-2*first*delta+pi)%(2*pi)-pi
            check(abs(new[offset+7])<=1.54,'outside rotation interval')
    return new


def example():
    x=synthetic()
    observed,J=response(x)
    r=[rank(J,tol) for tol in (1.e-7,1.e-10)]
    check(r==[65,65],"numerical rank")
    worst_y=worst_J=0.
    middle=('SX',0,0)
    baseline=camera(x,middle,False)[0]
    differences=[]
    rotations=set()
    for mask in range(16):
        y=change(x,mask)
        rotations.add(tuple(y[40::8]))
        alt,K=response(y)
        worst_y=max(worst_y,max(abs(a-b) for a,b in zip(observed,alt)))
        worst_J=max(worst_J,max(abs(a-b) for r,s in zip(J,K) for a,b in zip(r,s)))
        if mask in (1,2,4,8):
            differences.extend(abs(a-b) for a,b in zip(baseline,camera(y,middle,False)[0]))
    lower=.18*exp(-.55-1.95*.5*log(1.5))
    check(len(rotations)==16 and worst_y<1.e-12 and worst_J<1.e-11,"alias check")
    check(min(differences)>lower,"midpoint separation")
    return dict(local_rank_numerical=r[0], distinct_rotation_vectors=len(rotations),
                max_visibility_discrepancy=worst_y,max_jacobian_discrepancy=worst_J,
                max_derivative_check_error=derivative_check(x,J),
                min_one_source_midpoint_difference=min(differences),
                universal_one_source_midpoint_lower_bound=lower)


if __name__=='__main__':
    print(json.dumps(dict(exact_count=count(), synthetic_example=example()),indent=2,allow_nan=False))
