"""Three-channel Pauli readout. Frame algebra and identifiable log-gain directions."""
import math

def _pz_allowed(a,b):
    m=((a>>3)&b)^((b>>3)&a)
    return (m&7) in (0,3,5,6)

def _pz_frame(g):
    return [((g[0] if i&1 else 0)^(g[1] if i&2 else 0)^(g[2] if i&4 else 0)) for i in range(1,8)]

def _pz_frames():
    # Smallest independent triple per subspace, then deterministic wiring.
    groups=[]
    for a in range(1,64):
        for b in range(a+1,64):
            if b>a^b or not _pz_allowed(a,b):continue
            for c in range(b+1,64):
                if c!=a^b and c==min(c,c^a,c^b,c^a^b) and _pz_allowed(a,c) and _pz_allowed(b,c):
                    groups.append((a,b,c))
    return groups

_PZ_BASE=_pz_frames()
_PZ_BITS=tuple(tuple((m>>k)&1 for k in range(3)) for m in range(1,8))
def _pz_code(q):
    if type(q)!=dict or set(q)!= {'frame'} or type(q['frame']) is not int or not 0<=q['frame']<135:
        raise ValueError('frame index')
    return q['frame']

def _pz_label(k):
    g=_PZ_BASE[k]
    # Fixed invertible rewiring pattern from the instrument setting.
    order=(0,1,2) if k%3==0 else ((1,2,0) if k%3==1 else (2,0,1))
    x,y,z=(g[t] for t in order)
    return _pz_frame((x^y if k%2 else x,y^z if k%5==0 else y,z))

def _pz_inv(A):
    a,b,c=A[0]
    _,d,e=A[1]
    _,_,f=A[2]
    co=[[d*f-e*e,c*e-b*f,b*e-c*d],[c*e-b*f,a*f-c*c,b*c-a*e],[b*e-c*d,b*c-a*e,a*d-b*b]]
    det=sum(t*v for t,v in zip(A[0],co[0]))
    if det<=1e-9:return None
    return [[v/det for v in r] for r in co]

def _pz_group(seq):
    entries=[[] for j in range(64)]
    for i in seq:
        for p,v in zip(_pz_label(i),_PZ_BITS):entries[p].append(v)
    G=[[0.]*3 for _ in range(3)]
    for vecs in entries:
        if len(vecs)<2:continue
        for a in vecs:
            for b in vecs:
                for j in range(3):
                    for k in range(3):
                        G[j][k]+=(a[j]-b[j])*(a[k]-b[k])/(2*len(vecs))
    return entries,G

def preview(queries):
    if type(queries) is not list or len(queries)>10:raise ValueError('plan')
    seq=[_pz_code(q) for q in queries]
    if len(seq)!=len(set(seq)):raise ValueError('repeat')
    entries,G=_pz_group(seq)
    h=sum(bool(r) for r in entries)
    v=_pz_inv(G)
    if v is None:
        rank=2 if any(G[i][i]*G[k][k]-G[i][k]**2>1e-10 for i,k in ((0,1),(0,2),(1,2))) else int(sum(G[i][i] for i in range(3))>1e-10)
    else:rank=3
    return dict(observables=h,log_rank=h+rank,unmeasured=63-h,free_slots=10-len(seq),
                gain_information=[[round(x,8) for x in r] for r in G])

def simulate(coefficients,visibility,d):
    if (type(coefficients) not in (list,tuple) or len(coefficients)!=63 or
        any(type(x) not in (int,float) or not -1<=x<=1 for x in coefficients) or
        type(visibility) not in (tuple,list) or len(visibility)!=3 or
        any(type(x) not in (int,float) or not 0<=x<=1 for x in visibility)):
        raise ValueError("63 real moments and three detector visibilities")
    f=_pz_label(_pz_code({'frame':d}))
    return dict(labels=f,readings=[coefficients[k-1]*math.prod(c for c,b in zip(visibility,v) if b)
                                  for k,v in zip(f,_PZ_BITS)])
