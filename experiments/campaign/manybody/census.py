"""PQ05 independent real-space check and adversarial readout census.
Runs on public parameters with no sample, online interaction or grader.
"""
from functools import lru_cache
from itertools import combinations, product
from pathlib import Path
import cmath
import math
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
import kernel


def require(ok,what):
    if not ok:raise ArithmeticError(what)


def _real(A):
    return [[z.real for z in r]+[-z.imag for z in r] for r in A]+[
            [z.imag for z in r]+[z.real for z in r] for r in A]


def _real_eigen(A):
    """Real Jacobi rotations on doubled sectors. Return eigenvectors by row."""
    n=len(A)
    V=[[float(i==j) for i in range(n)] for j in range(n)]
    for sweep in range(60):
        done=True
        for p in range(n):
            for q in range(p+1,n):
                if abs(A[p][q])<5.e-15:continue
                done=False
                angle=.5*math.atan2(2*A[p][q],A[q][q]-A[p][p])
                c,s=math.cos(angle),math.sin(angle)
                for col in A:
                    col[p],col[q]=c*col[p]-s*col[q],s*col[p]+c*col[q]
                for B in (A,V):
                    u,v=B[p],B[q]
                    B[p]=[c*x-s*y for x,y in zip(u,v)]
                    B[q]=[s*x+c*y for x,y in zip(u,v)]
                A[p][q]=A[q][p]=0.
        if done:return [r[i] for i,r in enumerate(A)],V
    raise ArithmeticError("real diagonalization")


def independent(k):
    """Tensor-product up/down states, direct matrix elements and doubled trace."""
    d=.77 if (k&4)==0 else 1.29
    phase=cmath.rect(1,(-1.13,-.38,.38,1.13)[k>>3]/5)
    J=[(.48,1.,1.48,1.,1.)[(j-(k%4))%5] for j in range(5)]
    levels=[]
    Z=0.
    for nu in range(6):
        states=[s for s in product((-1,1),repeat=5) if sum(s)==2*nu-5]
        H=[[0j]*len(states) for _ in states]
        for a,x in enumerate(states):
            H[a][a]=-.215*sum(x)-.14*x[2]
            for j in range(5):
                l=(j+1)%5
                H[a][a]+=J[j]*.25*d*x[j]*x[l]
                if x[j]!=x[l]:
                    y=list(x)
                    y[j],y[l]=x[l],x[j]
                    H[a][states.index(tuple(y))]=.5*J[j]*(phase if x[j]>0 else phase.conjugate())
        e,V=_real_eigen(_real(H))
        Z+=sum(math.exp(-w/.34) for w in e)
        levels.append((states,e,V))
    output=[]
    for q in range(5):
        W=[0.]*5
        for (x,e,v),(y,f,u) in zip(levels,levels[1:]):
            op=[[0j]*len(x) for _ in y]
            for i,s in enumerate(x):
                for j,t in enumerate(y):
                    diff=[r for r in range(5) if s[r]!=t[r]]
                    if len(diff)==1:op[j][i]=cmath.rect(5**-.5,math.tau*q*diff[0]/5)
            B=_real(op)
            for energy,state in zip(e,v):
                amp=[sum(a*b for a,b in zip(row,state)) for row in B]
                factor=math.exp(-energy/.34)/Z*.15/math.pi
                for energy2,other in zip(f,u):
                    y2=factor*sum(a*b for a,b in zip(amp,other))**2
                    for i in range(5):W[i]+=y2/((.2+.4*i+energy-energy2)**2+.0225)
        output.extend(W)
    return output


def codes():
    margin,err=1.,0.
    rows=[]
    spectra=[independent(m) for m in range(32)]
    for m,xs in enumerate(spectra):
        row=[]
        for i,x in enumerate(xs):
            q,b=divmod(i,5)
            err=max(err,abs(x-kernel._pq_record(m,q)[b]),
                    abs(x-spectra[m^24][5*((-q)%5)+b]))
            z=8*math.log(1+12*x)
            margin=min(margin,abs(z-round(z)))
            row.append(min(31,int(z)))
            require(row[-1]==kernel._pq_code(m,q,b),"code")
        rows.append(row)
    require(err<2.e-12 and margin>3.e-4,"numerics")
    print("800 intensities and twist reversal, maximum discrepancy %.3g; minimum bin margin %.8f"%(err,margin))
    return list(zip(*rows))


def census(G):
    # A failed panel contains some two models' common coordinates on all
    # but two slots. Enumerate forbidden triples / quadruples independently.
    def fixed(r):
        bad=set()
        for a,b in combinations(range(32),2):
            same=[i for i,t in enumerate(G) if t[a]==t[b]]
            bad.update(combinations(same,r-2))
        return [panel for panel in combinations(range(25),r)
                if not any(sub in bad for sub in combinations(panel,r-2))]
    n5,n6=len(fixed(5)),len(fixed(6))
    require((n5,n6)==(0,15),"fixed")
    print("Fixed panels of minimum distance 3 or larger:",n5,"of",math.comb(25,5),"and",n6,"of",math.comb(25,6))
    # Any ambiguous pair with one clean candidate can be made to agree
    # through the final scan. Two clean candidates can agree for two scans.
    masks=[set(sum(1<<m for m,x in enumerate(col) if x==c) for c in range(32)) for col in G]
    @lru_cache(None)
    def feasible(a,b,remaining,d):
        if (a|b)&((a|b)-1)==0:return True
        if d==0 or (d==1 and a) or (d==2 and a&(a-1)):return False
        for j in remaining:
            rest=tuple(y for y in remaining if y!=j)
            for w in sorted(masks[j],key=lambda h:bin(h&a).count("1"),reverse=True):
                if not feasible(a&w,(b&w)|(a&~w),rest,d-1):break
            else:return True
        return False
    require(not feasible((1<<32)-1,0,tuple(range(25)),4),"four adaptive channels")
    # Independent upper bound. Search four fixed channels. An unaltered
    # prefix must separate its model from all other one-error histories.
    plans=[]
    for prefix in combinations(range(25),4):
        if any(len(set(zip(*(G[j] for j in sub))))<32 for sub in combinations(prefix,3)):continue
        cells={}
        for m,clean in enumerate(zip(*(G[j] for j in prefix))):
            for p,c in product(range(4),range(32)):
                cell=clean[:p]+(c,)+clean[p+1:]
                cells.setdefault(cell,set()).add(m)
        decision={}
        for cell,candidates in cells.items():
            for j,column in enumerate(G):
                if j not in prefix and len({column[m] for m in candidates})==len(candidates):
                    decision[cell]=j
                    break
            else:break
        else:
            seen={}
            for m,clean in enumerate(zip(*(G[j] for j in prefix))):
                for p,c in product(range(5),range(32)):
                    cell=clean if p==4 else clean[:p]+(c,)+clean[p+1:]
                    j=decision[cell]
                    result=cell+(c if p==4 else G[j][m],)
                    require(seen.setdefault(result,m)==m,"ambiguous delayed policy")
            require(len(seen)==32*(1+5*31),"transcript count")
            plans.append((prefix,len(seen)))
    require(plans,"five scans")
    print("No adaptive four-scan policy. Feasible four-plus-one prefixes and unique transcripts",plans)


if __name__=="__main__":
    census(codes())
