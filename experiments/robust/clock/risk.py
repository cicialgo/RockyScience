"""Ramsey control with two preparation laws. Standard library, offline, single process."""
import hashlib
import json
import math
from fractions import Fraction
from itertools import combinations, product

N = 10
K = 5
DEN = 252 * 64**K


def rotate(v, axis, angle):
    x, y, z = axis
    a, b, c = v
    dot = x*a + y*b + z*c
    cross = (y*c - z*b, z*a - x*c, x*b - y*a)
    s, t = math.sin(angle), math.cos(angle)
    return tuple(t*u + s*w + (1-t)*dot*h for u,w,h in zip(v,cross,axis))


def probability(j,b,d):
    detuning = .44*(j-3)
    drive = 2.9*(1+.085*(b-1))
    length = math.hypot(detuning,drive)
    angle = length * math.pi / 5.8
    def direction(phase):
        return (drive*math.cos(phase)/length, drive*math.sin(phase)/length,
                detuning/length)
    time = (.8,1.7,2.9,4.3,6.2)[d//2]
    v = rotate((0.,0.,1.), direction(0.), angle)
    x,y,z = rotate(v,(0.,0.,1.),detuning*time)
    decay = math.exp(-.095*time)
    phase = math.pi/2*(d%2)+.17*time
    z = rotate((decay*x,decay*y,z),direction(phase),angle)[2]
    # Direct expansion for the two transverse components of the Bloch vector.
    t, c = drive/length, detuning/length
    x0, sine = t*c*(1-math.cos(angle)), t*math.sin(angle)
    z0 = math.cos(angle)+c*c*(1-math.cos(angle))
    angle_gap = detuning*time - phase
    expanded = z0*z0 + decay*((x0*x0-sine*sine)*math.cos(angle_gap)
                               + 2*x0*sine*math.sin(angle_gap))
    assert abs(expanded-z)<1e-13
    f = 32*(1+.92*z)
    return math.floor(f+.5),abs(f-math.floor(f)-.5)


def build():
    # A state packs the set of queried pulses and the subset returning one.
    # Conditional independence makes the pair sufficient regardless of order.
    weights = (1,2,3,5,7,10,14)
    worlds = []
    gaps = []
    for j,b in product(range(7),range(3)):
        probs, gap = zip(*(probability(j,b,d) for d in range(N)))
        worlds.append((j,weights[j]*(2,3,1)[b],weights[6-j]*(1,3,2)[b],probs))
        gaps.extend(gap)
    assert min(gaps)>1e-8
    summary = dict(quantized_table_sha256=hashlib.sha256(
        bytes(p for _,_,_,row in worlds for p in row)).hexdigest(),
        nearest_half_integer_gap=round(min(gaps),10))
    leaves, panels = {}, []
    for panel in combinations(range(N),K):
        entries = []
        for bits in product((0,1),repeat=K):
            s = sum((1 << (k+N)) + (v << k) for k,v in zip(panel,bits))
            a, b = [0]*7, [0]*7
            for j,u,v,probs in worlds:
                mass = math.prod((probs[k] if t else 64-probs[k]) for k,t in zip(panel,bits))
                a[j] += u * mass
                b[j] += v * mass
            def costs(m):
                t0,t1,t2 = sum(m),sum(j*x for j,x in enumerate(m)),sum(j*j*x for j,x in enumerate(m))
                return [t0*k*k-2*t1*k+t2 for k in range(7)]
            entries.append(s)
            leaves[s] = list(zip(costs(a),costs(b)))
        panels.append(entries)
        assert sum(leaves[s][0][0] for s in entries) == 64**K*6*sum(i*i*w for i,w in enumerate(weights))
        assert sum(leaves[s][0][1] for s in entries) == 64**K*6*sum((6-i)**2*w for i,w in enumerate(weights))
    nodes = {}
    for depth in reversed(range(K)):
        for group in combinations(range(N), depth):
            options = [i for i in range(N) if i not in group]
            for bits in product((0,1),repeat=depth):
                s = sum((1 << (k+N)) + (v << k) for k,v in zip(group,bits))
                nodes[s] = [(s + (1 << (i+N)), s + (1 << (i+N)) + (1 << i)) for i in options]
    summary.update(nonterminal_states=len(nodes), terminal_states=len(leaves), panels=len(panels))
    return leaves, nodes, panels, summary


def scalar(leaves,nodes,panels,adaptive,a,b):
    # Support oracle. Every arithmetic operation here is integral.
    values = {s: min((a*x+b*y,x,y) for x,y in pairs) for s,pairs in leaves.items()}
    if adaptive:
        for s,children in nodes.items():
            values[s] = min((values[u][0]+values[v][0],values[u][1]+values[v][1],
                             values[u][2]+values[v][2]) for u,v in children)
        return values[0], values
    return min(tuple(sum(values[s][j] for s in panel) for j in range(3))
               for panel in panels), values


def envelope(leaves,nodes,panels,adaptive):
    evaluated = []
    def support(a,b):
        best, values = scalar(leaves,nodes,panels,adaptive,a,b)
        evaluated.append(max(best[1:]))
        return best,values
    (_,x1,y1),_ = support(1,0)
    (_,x2,y2),_ = support(0,1)
    # The two endpoint deterministic policies prefer opposite laws.
    assert x1<y1 and x2>y2
    while True:
        a,b = y1-y2,x2-x1
        g = math.gcd(a,b)
        a,b = a//g,b//g
        assert a>0 and b>0
        (loss,x,y),values = support(a,b)
        assert loss<=a*x1+b*y1==a*x2+b*y2
        if loss == a*x1+b*y1 or x==y:
            return a,b,loss,values,min(evaluated),len(evaluated)
        if x < y:
            x1,y1 = x,y
        else:
            x2,y2 = x,y


def deterministic(leaves,nodes,panels,adaptive,a,b,values,upper):
    # Include equality to retain at least one feasible pure policy.
    cap = upper*(a+b)
    kept = {}
    largest = 0
    def compress(pairs):
        nonlocal largest
        by_first={}
        for x,y in pairs:
            if x not in by_first or by_first[x]>y:
                by_first[x]=y
        out=[]
        for x,y in sorted(by_first.items()):
            if not out or y<out[-1][1]:out.append((x,y))
        largest=max(largest,len(out))
        return out

    def merge(left,right,budget):
        for x,y in left:
            residual = budget - (a*x+b*y)
            for u,v in right:
                if a*u+b*v<=residual:
                    yield x+u,y+v

    if adaptive:
        # A child can spend at most its parent cap minus the sibling lower bound.
        # For a state reached in several ways use the most permissive allowance.
        allowed={0:cap}
        for s in reversed(nodes):
            if s not in allowed:continue
            for u,v in nodes[s]:
                if values[u][0]+values[v][0]>allowed[s]:continue
                allowed[u]=max(allowed.get(u,0),allowed[s]-values[v][0])
                allowed[v]=max(allowed.get(v,0),allowed[s]-values[u][0])
        for s,pairs in leaves.items():
            if s in allowed:
                kept[s]=compress((x,y) for x,y in pairs if a*x+b*y<=allowed[s])
        for s,children in nodes.items():
            if s not in allowed:continue
            def candidates():
                for u,v in children:
                    if values[u][0]+values[v][0]<=allowed[s]:
                        yield from merge(kept[u],kept[v],allowed[s])
            kept[s]=compress(candidates())
            assert kept[s]
        survivors=kept[0]
        screened=len(allowed)
    else:
        winners=[]
        screened=0
        for panel in panels:
            remaining=sum(values[s][0] for s in panel)
            if remaining>cap:continue
            screened+=1
            prefix=[(0,0)]
            for s in panel:
                remaining-=values[s][0]
                prefix=compress(merge(prefix,leaves[s],cap-remaining))
            winners.extend(prefix)
        survivors=compress(winners)
    opt=min(max(x,y) for x,y in survivors)
    assert opt<=upper
    return opt,screened,largest,len(survivors)


def tight_ranges(leaves,nodes,panels,adaptive,a,b,loss,values):
    """Extremal attainable differences A-B on the exact supporting line."""
    span={}
    for s,pairs in leaves.items():
        diffs=[x-y for x,y in pairs if a*x+b*y==values[s][0]]
        span[s]=(min(diffs),max(diffs))
    if adaptive:
        for s,edges in nodes.items():
            tight=[(span[u][0]+span[v][0],span[u][1]+span[v][1]) for u,v in edges
                   if values[u][0]+values[v][0]==values[s][0]]
            span[s]=(min(x for x,y in tight),max(y for x,y in tight))
        assert s==0 and len(tight)==2
        # Distinct first pulses can bracket zero with deterministic continuations.
        assert all(lo<0<hi for lo,hi in tight)
        return dict(tight_first_actions=len(tight),
                    first_actions_with_both_difference_signs=len(tight))
    tight_panels=[panel for panel in panels if sum(values[s][0] for s in panel)==loss]
    assert len(tight_panels)==1
    panel=tight_panels[0]
    assert sum(span[s][0] for s in panel)<0<sum(span[s][1] for s in panel)
    ties=sum(span[s][0]!=span[s][1] for s in panel)
    assert ties==1
    return dict(tight_panels=len(tight_panels), terminal_ties_on_tight_panel=ties)


def study(leaves,nodes,panels,adaptive):
    # First compute the pure optimum using the unweighted sum as the bound.
    initial,raw=scalar(leaves,nodes,panels,adaptive,1,1)
    pure,size,width,final=deterministic(leaves,nodes,panels,adaptive,1,1,raw,max(initial[1:]))
    # Second certificate with a different bound, optimized over prior mixtures.
    a,b,loss,values,upper,calls=envelope(leaves,nodes,panels,adaptive)
    mixed=Fraction(loss,(a+b)*DEN)
    answer,size2,width2,final2=deterministic(leaves,nodes,panels,adaptive,a,b,values,upper)
    assert pure==answer and mixed < Fraction(pure,DEN)
    evidence=tight_ranges(leaves,nodes,panels,adaptive,a,b,loss,values)
    record={
        "deterministic_scaled":pure,
        "deterministic_risk":round(pure/DEN,12),
        "randomized_exact":str(mixed),
        "randomized_risk":round(float(mixed),12),
        "support_weights_AB":[a,b],
        "minimum_weighted_scaled_loss":loss,
        "support_calls":calls,
        "retained_states_or_panels":{"unit_weights":size,"support_weights":size2},
        "largest_kept_frontier":{"unit_weights":width,"support_weights":width2},
        "root_frontier_size":{"unit_weights":final,"support_weights":final2},
        **evidence,
    }
    return record,Fraction(pure,DEN),mixed


def main():
    l,n,p,info=build()
    fixed,f_pure,f_mix=study(l,n,p,False)
    adaptive,a_pure,a_mix=study(l,n,p,True)
    assert a_mix < a_pure < f_mix < f_pure
    return {"scale":DEN,"model":info,"feedback":adaptive,"fixed_panel":fixed,
            "pure_feedback_advantage_over_mixed_panel":str(f_mix-a_pure),
            "pure_feedback_reduction_vs_pure_panel_pct":round(float(100*(1-a_pure/f_pure)),8),
            "root_randomization_reduction_vs_pure_feedback_pct":round(float(100*(1-a_mix/a_pure)),8)}


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit("Keep assertions enabled.")
    print(json.dumps(main(),sort_keys=True,indent=2))
