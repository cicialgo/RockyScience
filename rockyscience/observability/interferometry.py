"""Public dual-hand interferometer. Includes no observation or fitted instrument."""
import math

_PI_SITES=((0.,0.),(1.3,-.25),(.42,1.1),(-1.2,.54),(-.45,-1.55))
_PI_DIR=((-0.22,0.15),(.07,.23),(.24,-.04),(-.14,-.21))


def _pi_phase(t):
    return complex(math.cos(t),math.sin(t))


def _pi_setting(q,actual):
    if (type(q) is not dict or set(q)!={"field","mode","band","turn"}
        or q["field"] not in ("cal","sky") or q["mode"] not in ("P","X")):
        raise ValueError("Expected field cal/sky, mode P/X, band and turn.")
    n,t=q["band"],q["turn"]
    if actual:
        if type(n)!=int or type(t)!=int or abs(n)>4 or not 0<=t<=5:
            raise ValueError("Use integer band -4..4 and turn 0..5.")
    elif (type(n) not in (int,float) or type(t) not in (int,float)
          or not -5<=n<=5 or not -6<=t<=6):
        raise ValueError("Simulation accepts band -5..5 and turn -6..6.")
    return q["field"],q["mode"],n,t


def simulate(x,query,deriv=False,stride=1):
    if (type(stride) is not int or stride not in (1,2) or type(x) not in (tuple,list) or len(x)!=65 or type(deriv) is not bool or
        any(type(v) not in (int,float) or not -12<=v<=12 for v in x)):
        raise ValueError("Expected 65 finite entries within [-12,12] a boolean deriv flag and stride 1 or 2.")
    field,mode,n,t=_pi_setting(query,False)
    f=(1+n/12)**(-.5)
    logf=math.log(f)
    c,s=math.cos(math.pi*t/8),math.sin(math.pi*t/8)
    phase=[0.]+list(x[20:29])
    lag=[0.]+list(x[29:33])
    G=[math.exp(x[k]+x[10+k]*logf)*_pi_phase(phase[k]+(f-1)*lag[k//2]) for k in range(10)]
    values=[]
    rows=[]
    for i in range(5):
        j=(i+stride)%5
        a,b=(_PI_SITES[i][u]-_PI_SITES[j][u] for u in (0,1))
        l=-2*math.pi*f*(a*c-b*s)
        m=-2*math.pi*f*(a*s+b*c)
        for hand in (0,1):
            sign=1-2*hand
            p=2*i+hand
            q=2*j+(hand if mode=="P" else 1-hand)
            gain=G[p]*G[q].conjugate()
            if deriv:J=[0j]*65
            if field=="cal":
                vis=gain*(1 if mode=="P" else .25)
            else:
                vis=0j
                for k in range(33,65,8):
                    u,v,L,alpha,V,r,chi,rho=x[k:k+8]
                    incident=gain*math.exp(L+alpha*logf)*_pi_phase(l*u+m*v)
                    if mode=="P":
                        part=incident*(1+sign*V)
                        if deriv:J[k+4]=sign*incident
                    else:
                        pol=incident*_pi_phase(sign*(chi+2*n*rho))
                        part=pol*r
                        if deriv:
                            J[k+5]=pol
                            J[k+6]=sign*1j*part
                            J[k+7]=2*n*J[k+6]
                    vis+=part
                    if deriv:J[k:k+4]=[1j*l*part,1j*m*part,part,logf*part]
            values.extend((vis.real,vis.imag))
            if deriv:
                for index,orientation in ((p,1),(q,-1)):
                    J[index]=vis
                    J[10+index]=logf*vis
                    if index:J[19+index]=orientation*1j*vis
                    if index//2:J[28+index//2]=orientation*1j*(f-1)*vis
                rows.extend(([z.real for z in J],[z.imag for z in J]))
    return {"values":values,"jac":rows} if deriv else {"values":values}


def _pi_rank(rows):
    n=0
    for j in range(65):
        if n==len(rows):break
        pivot=max(range(n,len(rows)),key=lambda k:abs(rows[k][j]))
        if abs(rows[pivot][j])<=1e-9:continue
        rows[n],rows[pivot]=rows[pivot],rows[n]
        p=rows[n]
        for r in rows[n+1:]:
            if r[j]:
                scale=r[j]/p[j]
                for k in range(j+1,65):r[k]-=scale*p[k]
        n+=1
    return n


def preview(queries):
    if type(queries) is not list or len(queries)>6:
        raise ValueError("Use a list of up to six distinct exposure requests.")
    settings=[_pi_setting(q,True) for q in queries]
    if len(set(settings))!=len(settings):
        raise ValueError("Repeated setting.")
    nominal=[0.]*33
    for j,(u,v) in enumerate(_PI_DIR):
        nominal.extend([u,v,-.1*j,-.75+.18*j,.06-.04*j,.14+.03*j,.7*j-.9,.32*j-.5])
    rows=[]
    for q in queries:rows.extend(simulate(nominal,q,True)["jac"])
    rank=_pi_rank(rows)
    bands=sorted({n for field,mode,n,t in settings if field=="sky" and mode=="X"})
    gap=0
    for x,y in zip(bands,bands[1:]):gap=math.gcd(gap,y-x)
    return {"nominal_rank":rank,"nullity":65-rank,"sky_X_band_spacing_gcd":gap}
