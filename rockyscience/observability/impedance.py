"""Admittance and dissipation of a grounded square grid. Public forward implementation."""
import math

def _ports():
    return ([j for j in (1,4,7,10)] + [13*j+12 for j in (1,4,7,10)]
            + [168-j for j in (1,4,7,10)] + [13*(12-j) for j in (1,4,7,10)])

def _patches():
    out=[{} for _ in range(36)]
    for y in range(12):
        for x in range(12):
            k=13*y+x
            p=out[6*(y//2)+x//2]
            for a,b in [(k,k+1),(k,k+13),(k+1,k+14),(k+13,k+14)]:
                p[a,b]=p.get((a,b),0.)+.5
    return [[(i,j,v) for (i,j),v in q.items()] for q in out]

def _voltages(g,c,w,edges,drives):
    # Banded symmetric LDL^T, with a complex non-Hermitian admittance.
    a=[[0j]*14 for _ in range(169)]
    for t in a:t[0]=.009+(.030j*w)
    for k,es in enumerate(edges):
        for i,j,f in es:
            u=f*(g[k]+1j*w*c[k])
            a[i][0]+=u
            a[j][0]+=u
            a[i][j-i]-=u
    for i,r in enumerate(a):
        for p in range(1,min(14,169-i)):
            if r[p]==0:continue
            t=a[i+p]
            mul=r[p]/r[0]
            for q in range(p,min(14,169-i)):t[q-p]-=mul*r[q]
            r[p]=mul
    result=[]
    for drive in drives:
        z=[0j]*169
        z[_ports()[drive]]=1.
        for i,r in enumerate(a):
            amp=z[i]
            for j in range(1,min(14,169-i)):z[i+j]-=r[j]*amp
        for i in range(168,-1,-1):
            r=a[i]
            z[i]=z[i]/r[0]-sum(r[j]*z[i+j] for j in range(1,min(14,169-i)))
        result.append(z)
    return result

def simulate(g,c,w,drives=None,derivative=False,heat=()):
    if not (type(w) in (float,int) and .01<=w<=50 and type(derivative) is bool):
        raise ValueError("frequency or derivative")
    if not all(type(v) in (list,tuple) and len(v)==36 and
               all(type(t) in (float,int) and .001<=t<=10 for t in v) for v in [g,c]):
        raise ValueError("two positive material fields required")
    if drives is None:drives=list(range(16))
    for v,limit in ((drives,16),(heat,36)):
        if not (type(v) in (list,tuple) and len(v)<=limit and
             all(type(t) is int and 0<=t<limit for t in v) and len(set(v))==len(v)):
            raise ValueError("channel list")
    es=_patches()
    required=range(16) if derivative else drives
    z=_voltages(g,c,w,es,required)
    idx=list(drives) if derivative else list(range(len(drives)))
    ans={"response":[[z[d][j] for j in _ports()] for d in idx]}
    if derivative:ans["gradient"]=[[] for d in idx]
    if heat:ans["heat"]={}
    for k,edges in enumerate(es):
        if not derivative and k not in heat:continue
        jumps=[[u[i]-u[j] for i,j,f in edges] for u in z]
        if derivative:
            for r,d in enumerate(idx):
                y=[-f*val for (_,_,f),val in zip(edges,jumps[d])]
                ans["gradient"][r].append([sum(x*t for x,t in zip(y,delta)) for delta in jumps])
        if k in heat:
            m=[]
            for d in idx:
                y=[g[k]*f*val.conjugate() for (_,_,f),val in zip(edges,jumps[d])]
                m.append([sum(x*t for x,t in zip(y,jumps[e])).real for e in idx])
            ans["heat"][k]=m
    return ans

def _query(q):
    if (type(q) is not dict or set(q)!={"port","w"} or type(q["port"]) is not int or
        not 0<=q["port"]<16 or type(q["w"]) not in (int,float) or q["w"] not in (.4,1.5,2.8)):
        raise ValueError("port or frequency")
    return q["port"],q["w"]

def _sensitivity(queries):
    # Nominal derivative of each real and imaginary output with respect to g and c.
    rows=[]
    for w in sorted({w for p,w in queries}):
        group=[p for p,v in queries if w==v]
        d=simulate([1.]*36,[.35]*36,w,group,True)["gradient"]
        for block in d:
            for row in zip(*block):
                rows.extend([[z.real for z in row]+[-w*z.imag for z in row],
                             [z.imag for z in row]+[w*z.real for z in row]])
    return rows

def preview(queries):
    if type(queries) is not list or len(queries)>6:raise ValueError("settings")
    pairs=[_query(q) for q in queries]
    if len(set(pairs))!=len(pairs):raise ValueError("repeated shot")
    rows=_sensitivity(pairs)
    pivots=[]
    for j in range(72):
        if len(pivots)==len(rows):break
        i=len(pivots)
        k=max(range(i,len(rows)),key=lambda r:abs(rows[r][j]))
        if abs(rows[k][j])<1e-10:continue
        rows[i],rows[k]=rows[k],rows[i]
        pivots.append(abs(rows[i][j]))
        for r in range(i+1,len(rows)):
            v=rows[r][j]/rows[i][j]
            for t in range(j+1,72):rows[r][t]-=v*rows[i][t]
    return {"real_rank_at_uniform":len(pivots),"smallest_accepted_pivot":min(pivots,default=0.)}
