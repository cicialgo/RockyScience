"""Public projected rotating-sphere quadrature. No observations or uncertainty optimization."""
import math

_PH_RATES=(.19,.27,.36)
_PH_WAVES=(490,790,625)
_PH_X=(None,-.96,-.59,-.23,.15,.52,.91)


def _ph_query(q):
    if (type(q) is not dict or set(q)!={"orbit","band"} or
        type(q["orbit"]) is not int or not 0<=q["orbit"]<=11 or
        type(q["band"]) is not int or q["band"] not in _PH_WAVES[:2]):
        raise ValueError("Use integer orbit 0..11 and band 490 or 790.")
    return q["orbit"],q["band"]


def _ph_mesh(rate,orbit):
    if (type(rate) is not int or not 0<=rate<=2 or type(orbit) not in (int,float)
        or not -100<=orbit<=100):
        raise ValueError("Invalid rotation index or orbit.")
    for a in range(12):
        y=(2*a+1)/12-1
        radius=math.sqrt(1-y*y)
        for b in range(48):
            angle=2*math.pi*((b+.5)/48+_PH_RATES[rate]*orbit)
            mu=radius*math.cos(angle)
            if mu>1e-12:
                yield 8*(a//4)+b//6,radius*math.sin(angle),y,mu


def simulate(rate,orbit,band,centers,impact,spots=None):
    """Return affine rows and optionally fluxes at the user's hypothetical maps."""
    if (type(band) not in (int,float) or not 400<=band<=900 or
        type(impact) not in (int,float) or not -2<=impact<=2 or
        type(centers) not in (tuple,list) or not 1<=len(centers)<=32 or
        any(x is not None and (type(x) not in (int,float) or not -3<=x<=3) for x in centers)):
        raise ValueError("Invalid spectral or chord settings.")
    if spots is not None and (type(spots) not in (list,tuple) or len(spots)!=24
                             or any(type(x) not in (int,float) or not 0<=x<=1 for x in spots)):
        raise ValueError("Need 24 spot fractions from 0 to 1.")
    limb=.65-.0007*(band-490)
    contrast=math.expm1(14387769/(band*5700))/math.expm1(14387769/(band*4100))
    norm=4/(576*(1-limb/3))
    weights=[[0.]*24 for _ in centers]
    for j,x,y,mu in _ph_mesh(rate,orbit):
        light=norm*mu*(1-limb+limb*mu)
        for z,row in zip(centers,weights):
            if z is None or (x-z)**2+(y-impact)**2>.42**2:
                row[j]+=light
    rows=[[sum(w)]+[(contrast-1)*v for v in w] for w in weights]
    result={"rows":rows}
    if spots is not None:
        result["flux"]=[r[0]+sum(a*b for a,b in zip(spots,r[1:])) for r in rows]
    return result


def _ph_rank(matrix):
    rows=[list(r) for r in matrix]
    h=0
    for j in range(26):
        if h==len(rows):break
        idx=max(range(h,len(rows)),key=lambda k:abs(rows[k][j]))
        if abs(rows[idx][j])<1e-9:continue
        rows[idx],rows[h]=rows[h],rows[idx]
        row=rows[h]
        for a in rows[h+1:]:
            z=a[j]/row[j]
            for k in range(j+1,26):
                a[k]-=z*row[k]
        h+=1
    return h


def preview(queries):
    if type(queries) is not list or len(queries)>6:raise ValueError("At most six observations.")
    plans=[_ph_query(q) for q in queries]
    if len(set(plans))!=len(plans):raise ValueError("Duplicate observation.")
    ranks=[]
    for rate in range(3):
        matrix=[]
        for orbit,band in plans:
            rows=simulate(rate,orbit,band,_PH_X,.36*math.cos(math.pi*orbit/16))["rows"]
            matrix.extend([v[1:]+[int(band==490),int(band==790)] for v in rows])
        ranks.append(_ph_rank(matrix))
    return {"flux_rank_by_rotation":ranks,"unknowns":26,"channels":7*len(plans)}
