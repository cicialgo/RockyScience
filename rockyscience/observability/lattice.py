"""Public, deterministic Green matrix for a damped photonic lattice."""
import math


def _pl_vec(v,n):
    if type(v) not in (tuple,list) or len(v)!=n or any(
            type(x) not in (int,float) or not -1<=x<=1 for x in v):
        raise ValueError("Expected bounded real vector.")
    return list(map(float,v))


def _pl_q(q):
    if type(q) is not dict or set(q)!={"port","bus","field"} or any(
            type(v) is not int for v in q.values()) or not (
            0<=q["port"]<12 and 0<=q["bus"]<4 and -1<=q["field"]<=1):
        raise ValueError("Invalid spectrum request.")
    return q["port"],q["bus"],q["field"]


_PL_EDGES=tuple((j,j+1) for j in range(12) if j%4!=3)+tuple((j,j+4) for j in range(8))
_PL_FREQ=(-2.54,-1.8,-1.17,-.61,-.07,.48,1.12,1.86,2.58)
_PL_BASE=tuple(.51*math.sin(1.73*(j+1)) for j in range(12))
_PL_HOP=tuple(.88+.13*math.cos(2.37*(e+1)) for e in range(17))


def _pl_inv(a):
    n=len(a)
    for j,row in enumerate(a):
        row.extend(float(i==j) for i in range(n))
    for j in range(n):
        p=max(range(j,n),key=lambda i: abs(a[i][j]))
        a[j],a[p]=a[p],a[j]
        scale=1/a[j][j]
        pivot=[v*scale for v in a[j]]
        a[j]=pivot
        for i,row in enumerate(a):
            if i!=j and row[j]:
                t=row[j]
                a[i]=[v-t*w for v,w in zip(row,pivot)]
    return [row[n:] for row in a]


def simulate(x,heat,field,omega,deriv=False):
    """Return a retarded Green matrix, its local spectral weights and optional sensitivities."""
    x=_pl_vec(x,47)
    heat=_pl_vec(heat,4)
    field=_pl_vec([field],1)[0]
    if type(omega) not in (int,float) or not -5<=omega<=5 or type(deriv) is not bool:
        raise ValueError("Expected a frequency in [-5,5] and a Boolean derivative flag.")
    A=[[0j]*12 for _ in range(12)]
    for j in range(12):
        A[j][j]=omega+.23j-_PL_BASE[j]-x[j]-(.39+x[35+j])*heat[j%4]
    links=[]
    for e,(u,v) in enumerate(_PL_EDGES):
        j=3*(u//4)
        loops=range(j,j+u%4) if v-u==4 else ()
        t=sum(x[29+k]+.53*field for k in loops)
        z=_PL_HOP[e]*math.exp(x[12+e])*complex(math.cos(t),math.sin(t))
        A[v][u],A[u][v]=-z,-z.conjugate()
        links.append((u,v,z,loops))
    G=_pl_inv(A)
    out={"G":G,"density":[-r[j].imag for j,r in enumerate(G)]}
    if deriv:
        jac=[]
        for p,row in enumerate(G):
            a=[-(row[j]*G[j][p]).imag for j in range(12)]
            d=a+[0.]*23+[a[j]*heat[j%4] for j in range(12)]
            for e,(u,v,z,loops) in enumerate(links):
                f=row[v]*z*G[u][p]
                b=row[u]*z.conjugate()*G[v][p]
                d[12+e]=-(f+b).imag
                for k in loops:
                    d[29+k]-=(f-b).real
            jac.append(d)
        out["jac"]=jac
    return out


def _pl_rank(rows):
    # Greedy row pivoting with reorthogonalization. The ratio is a pivot
    # diagnostic only, without identifying a direction or a preferred panel.
    rows=[r[:] for r in rows]
    piv=[]
    while rows and len(piv)<47:
        k=max(range(len(rows)),key=lambda j: sum(v*v for v in rows[j]))
        r=rows.pop(k)
        norm=math.sqrt(sum(v*v for v in r))
        if norm<=1.e-9*(piv[0] if piv else 1.):
            break
        piv.append(norm)
        r=[v/norm for v in r]
        for _ in range(2):
            for j,b in enumerate(rows):
                t=sum(x*y for x,y in zip(r,b))
                rows[j]=[v-u*t for v,u in zip(b,r)]
    return len(piv),round(piv[-1]/piv[0],12) if piv else None


def preview(queries):
    if type(queries) is not list or len(queries)>6:
        raise ValueError("Expected a list of up to six distinct spectra.")
    seen=set()
    rows=[]
    for q in queries:
        p,b,f=_pl_q(q)
        if (p,b,f) in seen:
            raise ValueError("Repeated setting.")
        seen.add((p,b,f))
        heat=[int(k==b) for k in range(4)]
        for w in _PL_FREQ:
            rows.append(simulate([0.]*47,heat,f,w,True)["jac"][p])
    r,s=_pl_rank(rows)
    return {"rows":len(rows),"nominal_rank":r,"nominal_nullity":47-r,"pivot_ratio":s}
