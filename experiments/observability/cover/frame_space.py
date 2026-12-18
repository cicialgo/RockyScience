"""Enumeration of near-minimal Pauli tomography covers. No sample inputs."""
import itertools,math,collections,json
from pathlib import Path
from functools import reduce
from operator import xor

def pairing(u,v):
    return sum(((u>>i&1)*(v>>(i+3)&1)+(v>>i&1)*(u>>(i+3)&1)) for i in range(3))%2

def words(basis):
    return tuple(reduce(xor,(e for i,e in enumerate(basis) if b>>i&1),0) for b in range(1,1<<len(basis)))

def frames():
    labels={}
    for t in itertools.combinations(range(1,64),3):
        if t[0]^t[1]==t[2] or any(pairing(i,j) for i,j in itertools.combinations(t,2)):continue
        labels.setdefault(tuple(sorted(words(t))),t)
    assert len(labels)==135
    return list(labels.values())

def bits(mask):
    while mask:
        bit=mask&-mask
        mask-=bit
        yield bit.bit_length()-1

def covers(bases):
    """Partition the labels outside the repeated subspace, keeping its multiplicities."""
    full=(1<<64)-2
    masks=tuple(sum(1<<p for p in words(gs)) for gs in bases)
    repeat=masks[0]
    assert repeat==254
    avoid=full^repeat
    incident=[sum(1<<k for k,m in enumerate(masks) if m>>j&1) for j in range(64)]
    ok=[sum(1<<k for k,x in enumerate(masks) if not x&m&avoid) for m in masks]
    def visit(remaining,possible,once,twice,taken):
        if not remaining:
            if len(taken)==10 and twice==repeat:yield tuple(sorted(taken))
            if len(taken)==9 and once==repeat and not twice:yield tuple(sorted(taken+(0,)))
            return
        if not possible or remaining.bit_count()>7*(10-len(taken)):return
        choices=possible
        num=200
        for j in bits(remaining):
            alt=incident[j]&possible
            n=alt.bit_count()
            if not n:return
            if n<num:
                choices=alt
                num=n
                if n==1:break
        for k in bits(choices):
            m=masks[k]
            allowed=possible&ok[k]
            again=m&once
            for j in bits(again):allowed&=~incident[j]
            yield from visit(remaining&~m,allowed,once|(m&repeat),twice|again,taken+(k,))
    yield from visit(avoid,(1<<135)-2,0,0,())

def dual(gs):
    xs=[]
    for j in range(3):
        xs.append(next(i for i in range(1,64) if all(pairing(i,k)==int(l==j) for l,k in enumerate(gs))
                   and all(not pairing(i,k) for k in xs)))
    return gs+tuple(xs)

def wiring(k,gs):
    x,y,z=gs[k%3:]+gs[:k%3]
    return words((x^(y if k%2 else 0),y^(z if k%5==0 else 0),z))

def catalogue():
    bases=frames()
    options=list(covers(bases))
    assert len(set(options))==len(options)
    placements={tuple(sorted(words(gs))):k for k,gs in enumerate(bases)}
    wiring_bits=[{v:j for j,v in enumerate(wiring(i,gs),1)} for i,gs in enumerate(bases)]
    dist=collections.Counter()
    rank=quality=0
    for current,gs in enumerate(bases):
        perm=(0,)+words(dual(gs))
        assert len(set(perm))==64
        transform=[placements[tuple(sorted(perm[k] for k in words(u)))] for u in bases]
        assert transform[0]==current and len(set(transform))==135
        X=words(gs)
        lookup=[tuple(wiring_bits[j].get(v,0) for v in X) for j in transform]
        for cover in options:
            p=[[] for _ in X]
            for i in cover:
                for u,v in zip(p,lookup[i]):
                    if v:u.append(v)
            a=b=c=d=e=f=0
            for u,v in p:
                x=(u&1)-(v&1)
                y=(u>>1&1)-(v>>1&1)
                z=(u>>2)-(v>>2)
                a+=x*x;b+=x*y;c+=x*z;d+=y*y;e+=y*z;f+=z*z
            det=a*(d*f-e*e)-b*(b*f-e*c)+c*(b*e-c*d)
            trace=(d*f-e*e)+(a*f-c*c)+(a*d-b*b)
            assert det>=0
            dist[('spread' if cover[0]==0 else 'other', 'calibrated' if det>0 else 'deficient',
                 'meets' if det>0 and 50*trace<=49*det else 'misses')]+=1
            rank+=int(det>0)
            quality+=int(det>0 and 50*trace<=49*det)
    return dict(sets=math.comb(135,10),per_subspace=len(options),single_cover=len(options)*135,
                includes_excess_frame=135*sum(0 in t for t in options),full_rank=rank,
                meets_uncertainty_threshold=quality,distribution={' '.join(k):v for k,v in sorted(dist.items())})
if __name__=='__main__':
    print(json.dumps(catalogue(),indent=2,sort_keys=True))
