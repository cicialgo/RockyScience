"""Independent deterministic audit. Run python3 -ISB rig_audit.py (3.10+).

Decimal parameters are transcribed from the dated plan, independent of rig_lab.
All physical calculations and rounding decisions use Gaussian integer arithmetic.
Floating point enters only for presentation and comparison with the release.
"""
from collections import Counter
import csv
from hashlib import sha256
from itertools import permutations, combinations
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
PLAN = '051f099e5056992ff55da5bea4beda1003b826fbf4d81504bb6ef96747bb0f6a'
UNITS = ((50,10,54),(58,11,88),(65,12,144),(72,13,72),(83,14,120),(92,15,183))
LOAD = ("000000","012345","543210","251403","304152")
ALL = list(permutations(range(6)))
N = len(ALL)
ACT = range(15)
FULL = (1 << N)-1

def require(ok, reason):
    if not ok:
        raise ArithmeticError(reason)

def mul(x,y):
    a,b=x
    c,d=y
    return a*c-b*d,a*d+b*c

def cramer(order,action):
    """Integer (re, im, positive denominator) of joint base amplitude.

    Multiply each row, including the driving force, by 10,000. Only the
    identity permutation and the six base-leaf transpositions contribute
    to the determinant. The cofactor at entry (0,0) is a diagonal product.
    """
    w=(9,12,15)[action%3]
    d0=(12500-150*w*w,180*w)
    prod=(1,0)
    trans=(0,0)
    for j,cartridge in enumerate(order):
        mass,damping,k=UNITS[cartridge]
        mass+=8*int(LOAD[action//3][j])
        s=(100*k,10*w*damping)
        d=(s[0]-mass*w*w,s[1])
        d0=d0[0]+s[0],d0[1]+s[1]
        old=mul(trans,d)
        new=mul(mul(s,s),prod)
        trans=old[0]+new[0],old[1]+new[1]
        prod=mul(prod,d)
    diagonal=mul(d0,prod)
    a,b=diagonal[0]-trans[0],diagonal[1]-trans[1]
    den=a*a+b*b
    require(den>0, 'singular')
    r,i=mul(prod,(a,-b))
    return 4000*r,4000*i,den

def nearest(n,d,scale):
    q,r=divmod(n*scale,d)
    return q+int(2*r>d or (2*r==d and q%2==1))

def bins(a, scale):
    return tuple(nearest(n,a[-1],scale) for n in a[:2])

def table(raw, scale):
    labels=[]
    margin_num,margin_den=1,1
    for act,line in enumerate(raw):
        col=[]
        for i,r in enumerate(line):
            value=bins(r,scale)
            col.append(value)
            for component,n in enumerate(r[:2]):
                d=r[2]
                quant_error=abs(n*scale-value[component]*d)
                # Distance to a bin boundary, in the physical amplitude unit.
                num,den=d-2*quant_error,2*d*scale
                require(num>=0, 'rounding')
                if num*margin_den<margin_num*den:
                    margin_num,margin_den=num,den
                    location=(act,i,component)
        labels.append(col)
    return labels,margin_num/margin_den,location

def bits(labels):
    """For each state and action, mask every assignment sharing its result."""
    result=[]
    for values in labels:
        masks={}
        for i,key in enumerate(values):
            masks[key]=masks.get(key,0) | (1<<i)
        require(sum(masks.values())==FULL, 'partition')
        result.append([masks[key] for key in values])
    return result

def indices(mask):
    while mask:
        bit=mask & -mask
        yield bit.bit_length()-1
        mask-=bit

def optimize(columns):
    pairs={}
    singles=[]
    adaptive=[]
    policies={}
    # A first reading exposes exactly one of the masks. Each decision below
    # depends only on this mask, never on which assignment generated it.
    for a in ACT:
        first=columns[a]
        singles.append((-sum(x.bit_count()==1 for x in first),sum(x.bit_count() for x in first),a))
        for b in ACT:
            if a==b: continue
            pairs[a,b]=[(x&y).bit_count() for x,y in zip(first,columns[b])]
        policy={}
        for mask in set(first):
            options=[]
            for b in ACT:
                if a!=b:
                    sizes=[pairs[a,b][i] for i in indices(mask)]
                    options.append((-sizes.count(1),sum(sizes),b))
            policy[mask]=min(options)[2]
        policies[a]=[policy[m] for m in first]
        sizes=[pairs[a,b][i] for i,b in enumerate(policies[a])]
        adaptive.append((-sizes.count(1),sum(sizes),a))
    fixed=[(-v.count(1),sum(v),a,b) for (a,b),v in pairs.items() if a<b]
    bare=[opt for opt in fixed if opt[-1]<3]
    require(len(bare)==3 and len(fixed)==105,'menu')
    best_fixed=min(fixed)
    af=min(adaptive)[2]
    ff=pairs[best_fixed[2:]]
    aa=[pairs[af,b][i] for i,b in enumerate(policies[af])]
    require(min(ff+aa)>=1,'lost true assignment')
    def stats(sizes):
        return {'singletons':sizes.count(1),'support_total':sum(sizes),
                'support_histogram_per_state':dict(sorted(Counter(sizes).items()))}
    e=314
    opt={'single':min(singles),'fixed_pair':min(fixed),'adaptive_pair':min(adaptive),'bare_pair':min(bare)}
    return opt, {
        'fixed':stats(ff),'adaptive':stats(aa),
        'adaptive_first_ties':[a for s,c,a in adaptive if (s,c)==min(adaptive)[:2]],
        'fixed_pair_ties':[[i,j] for s,c,i,j in fixed if (s,c)==best_fixed[:2]],
        'first_action_then_optimal_second':[-o[0] for o in adaptive],
        'myopic_first_then_optimal_second':-adaptive[min(singles)[2]][0],
        'adaptive_second_counts':dict(sorted(Counter(policies[af]).items())),
        'unique_under_adaptive_only':sum(x==1 and y!=1 for x,y in zip(aa,ff)),
        'unique_under_fixed_only':sum(x!=1 and y==1 for x,y in zip(aa,ff)),
        'example':{'myopic':[min(singles)[2],policies[min(singles)[2]][e]],'adaptive':[af,policies[af][e]],
                   'support_myopic':pairs[min(singles)[2],policies[min(singles)[2]][e]][e],
                   'support_adaptive':aa[e],'support_fixed':ff[e]}}

def main():
    require(sha256((ROOT/'Physics-Plan.md').read_bytes()).hexdigest()==PLAN,'plan')
    for n in (-5,-3,-1,1,3,5):
        require(nearest(n,2,1)==round(n/2),'ties')
    raw=[[cramer(p,a) for p in ALL] for a in ACT]
    require(all(i<0 for row in raw for r,i,d in row), 'passivity')
    results={}
    exact={}
    summaries={}
    for scale in (2000,500,200):
        key=str(1/scale)
        labels,margin,where=table(raw, scale)
        exact[scale]=labels
        require(margin>0 and all(len(set(row))==1 for row in labels[:3]), 'tie or bare asymmetry')
        summary,other=optimize(bits(labels))
        summaries[key]=summary
        results[key]={'boundary_margin':margin,'closest_action_state_axis':where,
                      'optimal_singles_cost_actions':{k:[-v[0],*v[1:]] for k,v in summary.items()},**other}
    # Only after computing the full audit, compare the production kernels and table.
    sys.path.insert(0,str(ROOT.parents[1]))
    from rockyscience import rig_lab as rig
    require(list(rig.ORDERS)==ALL,'indexing')
    offsets={}
    for method in (rig.response, rig.direct):
        maximum=0.
        for a,row in enumerate(raw):
            for i,(r,j,d) in enumerate(row):
                z=method(ALL[i],a)
                maximum=max(maximum,abs(z-complex(r/d,j/d)))
                for scale,truth in exact.items():
                    require(rig.quantize(z,1/scale)==truth[a][i], 'different observation')
        offsets[method.__name__]=maximum
        require(maximum < min(row['boundary_margin'] for row in results.values()), 'quantization instability')
    # Ask the actual lab for the first and all reachable second actions.
    lab = rig.RigLab()
    first = lab.probe({"op":"design"})
    start = first["action"]
    observed = exact[500]
    masks=bits(observed)
    decisions={}
    counts=[]
    for i in range(N):
        label=observed[start][i]
        if label not in decisions:
            lab.observations={start:label}  # synthetic first reply, no ID revealed
            follow=lab.probe({"op":"design"})
            mask=masks[start][i]
            options=[]
            for b in ACT:
                if b!=start:
                    sizes=[(mask&masks[b][j]).bit_count() for j in indices(mask)]
                    options.append((-sizes.count(1),sum(sizes),b))
            best,second_cost,b=min(options)
            require((follow["action"], follow["unique_after_plan"], follow["expected_remaining"])==
                    (b,-best,second_cost/mask.bit_count()), 'lab second decision')
            decisions[label]=b
        b=decisions[label]
        counts.append((masks[start][i]&masks[b][i]).bit_count())
    require((-counts.count(1),sum(counts),start)==summaries['0.002']['adaptive_pair'], 'lab optimality')
    require(first['unique_after_plan']==counts.count(1) and first['expected_remaining']==sum(counts)/N,
            'lab self-report')
    results['0.002']['interactive']={'first':start,'first_bins':len(decisions),
                                   'singletons':counts.count(1),'support_total':sum(counts)}
    # Only for the real example, also replay the original acquisition method.
    demo=rig.RigLab()
    for t in range(2):
        a=demo.probe({"op":"design"})["action"]
        data=demo.acquire({"action":a})
        require(tuple(data["bins_re_im"])==observed[a][314],'example observation')
    require(tuple(demo._remaining())==(314,),'example identification')
    with (ROOT/'results.csv').open() as f:
        rows=list(csv.DictReader(f))
    require(len(rows)==12,'incomplete table')
    pending={(k,n) for k in summaries for n in summaries[k]}
    for row in rows:
        cell=(row['width'],row['design'])
        pending.remove(cell)
        s,c,*actions=summaries[cell[0]][cell[1]]
        require((int(row['unique']),int(row['total']),row['mean_candidates'])==(-s,N,f'{c/N:.6f}'), 'score')
        require([int(x) for x in (row['action_or_first'],row['second_if_fixed']) if x]==actions, 'action')
    print(json.dumps(dict(plan_sha256=PLAN,assignments=N,actions=len(ACT),
                          max_abs_error_against_integer=offsets,results=results), indent=2))

if __name__=='__main__':
    main()
