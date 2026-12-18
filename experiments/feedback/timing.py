"""Exact value of delayed feedback in a six-mount linear system. Python 3.10+."""
from collections import defaultdict, Counter
import csv
from fractions import Fraction
from itertools import combinations, permutations, product
from pathlib import Path
import sys

A = range(15)
ORDERS = list(permutations(range(6)))
CHANNELS = ('known', 'real', 'imaginary', 'both')
UNITS = [(50,10,54),(58,11,88),(65,12,144),(72,13,72),(83,14,120),(92,15,183)]
PROFILES = ('000000','012345','543210','251403','304152')
WIDTHS = (500, 2000, 200)
HEADER = ('width','channels','states','fixed','early','late','sequential','early_gain','late_gain','extra_sequential')

def require(ok, what):
    if not ok: raise ValueError(what)

def response(order, a):
    """Exact base response via Schur reduction in units of 1/10000."""
    f = (9,12,15)[a%3]
    real, imag = Fraction(12500-150*f*f), Fraction(180*f)
    for i,d in zip(order,PROFILES[a//3]):
        mass, visc, spring = UNITS[i]
        x,y = spring*100, 10*visc*f
        b = (mass+8*int(d))*f*f
        den = (x-b)**2 + y*y
        real -= Fraction(b*(x*(x-b)+y*y),den)
        imag += Fraction(b*b*y,den)
    den = real**2+imag**2
    return 4000*real/den,-4000*imag/den

def grid():
    return [[response(p,a) for p in ORDERS] for a in A]

def readings(table, resolution, channels):
    require(channels in CHANNELS, 'channel')
    offsets = tuple(product(*[(-1,0,1) if channels in (c,'both') else (0,)
                             for c in ('real','imaginary')]))
    out = []
    for col in table:
        base = [(round(resolution*x),round(resolution*y)) for x,y in col]
        out.append([(x+u,y+v) for x,y in base for u,v in offsets])
    return out

def compress(col):
    index = {}
    return [index.setdefault(x,len(index)) for x in col],len(index)

def choose_best(archive,scores):
    for i,v in enumerate(scores):
        if v>archive[i]:archive[i]=v

def all_four(table):
    # Each label is a pair of binned readings. Compress labels only within an action.
    cols,sizes=zip(*(compress(col) for col in table))
    fixed = late = 0
    early = [[0]*n for n in sizes]
    sequential = [[0]*n for n in sizes]
    for a,b in combinations(A,2):
        # Simultaneously handle both orders of the first two settings.
        cells=defaultdict(list)
        for h,ab in enumerate(zip(cols[a],cols[b])):
            cells[ab].append(h)
        # A singleton after two measurements remains unique for every final action.
        unresolved=[]
        ua,ub=[0]*sizes[a],[0]*sizes[b]
        for (x,y),ids in cells.items():
            if len(ids)>1:unresolved.append((x,y,ids))
            else:
                ua[x]+=1
                ub[y]+=1
        best=[0]*len(unresolved)
        for c in A:
            if c in (a,b):continue
            v,w=ua.copy(),ub.copy()
            col=cols[c]
            for j,(x,y,ids) in enumerate(unresolved):
                if len(ids)==2:
                    wins=2*int(col[ids[0]]!=col[ids[1]])
                else:
                    bins=Counter(col[h] for h in ids)
                    wins=sum(n==1 for n in bins.values())
                v[x]+=wins
                w[y]+=wins
                if wins>best[j]:best[j]=wins
            fixed=max(fixed,sum(v))
            choose_best(early[a],v)
            choose_best(early[b],w)
        for (x,y,_),k in zip(unresolved,best):
            ua[x]+=k
            ub[y]+=k
        late=max(late,sum(ua))
        choose_best(sequential[a],ua)
        choose_best(sequential[b],ub)
    ea,seq=max(map(sum,early)),max(map(sum,sequential))
    require(0<=fixed<=min(ea,late)<=max(ea,late)<=seq<=len(table[0]),'nested policy bounds')
    return fixed,ea,late,seq

def records():
    table=grid()
    for resolution,channel in product(WIDTHS,CHANNELS):
        cols=readings(table,resolution,channel)
        n=len(cols[0])
        f,e,l,s=all_four(cols)
        yield (str(1/resolution),channel,n,f,e,l,s,e-f,l-f,s-max(e,l))

def main():
    out=csv.writer(sys.stdout,lineterminator='\n')
    out.writerow(HEADER)
    result=[]
    for row in records():
        result.append(list(map(str,row)))
        out.writerow(row)
        sys.stdout.flush()
    if sys.argv[1:]==['--emit']:return
    with Path(__file__).with_name('results.csv').open(newline='') as src:
        rd=csv.reader(src)
        require(next(rd)==list(HEADER) and list(rd)==result,'check supplied results')
if __name__=='__main__':main()
