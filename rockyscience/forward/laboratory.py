"""Independent checks for explicit forward experiments. No file access or stored observations."""
import cmath
import math
from . import flow, spin, thermal, wave

EXAMPLES=[
    {"op":"wave","p":[.1,-.3,0,.2],"q":[.3,.2,-.1,0],"x":[0,1,0,-1],"k":1.25,"column":9},
    {"op":"thermal","theta":[.8]*9+[.12,.3,.4,.04,.05],
     "initial":[.25]*10,"ambient":[.2,.3],"power":[.8,.3,.2,.1]*6,"column":14},
    {"op":"spin","theta":[1,.15,.04,.03,.2],"pulse":[[.5,0],[0,.5],[-.2,.2]],"column":5},
    {"op":"flow","a":[1,1.2]*12,"pressure":[.2,1.4,1,-.9]*6,"column":24}
]


def _require(test, reason):
    if not test:
        raise ValueError(reason)


def _shape(q, fields, optional=()):
    _require(set(fields)<=q.keys()<=set(fields)|set(optional)|{"op","column"},
             "Expected "+", ".join(fields)+" and optional column.")


def _finite_check(values, col, lo, hi, fun, h, analytic, atol=2e-7, rtol=2e-5):
    """Finite difference of the independent solver at one selected input coordinate."""
    _require(type(col) is int and 0<=col<len(values),f"column range is 0 to {len(values)-1}.")
    x=values[col]
    direction=1 if x-2*h<=lo else -1 if x+2*h>=hi else 0
    coeffs=((-2,1),(-1,-8),(1,8),(2,-1)) if not direction else tuple(
        (j*direction,v*direction) for j,v in enumerate((0,48,-36,16,-3)) if j)
    center=fun(values)
    _require(len(center)==len(analytic),"Unexpected sensitivity length.")
    def approximate(step):
        out=[0.]*len(center)
        for j,mult in coeffs:
            other=values[:]
            other[col]+=j*step
            _require(lo<=other[col]<=hi,"Unresolved finite-difference step.")
            for i,y in enumerate(fun(other)):
                out[i]+=mult*(y-center[i])
        return [x/(12*step) for x in out]
    coarse,fine=approximate(h),approximate(h/2)
    delta=[abs(a-b) for a,b in zip(analytic,fine)]
    change=[abs(a-b) for a,b in zip(coarse,fine)]
    ratios=[max(d,c)/(atol+rtol*max(abs(a),abs(b))) for d,c,a,b in zip(delta,change,analytic,fine)]
    _require(all(map(math.isfinite,delta+change+ratios)),"Unresolved sensitivity.")
    return center,fine,dict(column=col,derivative_max=max(delta),step_difference_max=max(change),
                            scaled_max=max(ratios),step=h,one_sided=bool(direction))


def _column(q,size):
    c=q.get("column",0)
    _require(type(c) is int and 0<=c<size,f"column range is 0 to {size-1}.")
    return c


def _pairs(a):
    return [[v.real,v.imag] for v in a]


def _direct_wave(z,k,n):
    """Separable DFT propagation. The source kernel instead forms dense circulant operators."""
    p,q,x=z[:n],z[n:2*n],z[2*n:]
    v=[cmath.exp(1j*r) for r in x]
    angles=[cmath.exp(2j*math.pi*r/n) for r in range(n)]
    for step,phase in ((.13,p),(.21,q),(.17,None)):
        spectrum=[sum(y*angles[-(i*j)%n] for j,y in enumerate(v)) for i in range(n)]
        spectrum=[y*cmath.exp(-1j*step*min(i,n-i)**2/k) for i,y in enumerate(spectrum)]
        v=[sum(y*angles[(i*j)%n] for j,y in enumerate(spectrum))/n for i in range(n)]
        if phase is not None:
            v=[y*cmath.exp(1j*k*u) for y,u in zip(v,phase)]
    return v


def diffraction(q):
    _shape(q,("p","q","x","k"))
    p,b,x,k=(q[key] for key in ("p","q","x","k"))
    _require(all(type(v) is list for v in (p,b,x)),"Three phase arrays required.")
    y,dp,dq,dx=wave.simulate(p,b,x,k,deriv=True)
    n=len(p)
    col=_column(q,3*n)
    analytic=[row[col%n] for row in (dp,dq,dx)[col//n]]
    ref,fd,stats=_finite_check(p+b+x,col,-1e4,1e4,lambda z:_direct_wave(z,k,n),1e-4,analytic)
    power=abs(math.fsum(abs(a)**2 for a in y)-n)
    err=max(abs(a-b) for a,b in zip(y,ref))
    phase=max(abs(sum(row)-1j*gain*val) for M,gain in ((dp,k),(dq,k),(dx,1.))
              for row,val in zip(M,y))
    return dict(op="wave",field_re_im=_pairs(y),analytic_re_im=_pairs(analytic),finite_re_im=_pairs(fd),
                power_residual=power,phase_residual=phase,forward_error=err,
                consistent=max(power,err,phase)<1e-9 and stats["scaled_max"]<=1,**stats)


def _direct_slab(v,initial,ambient):
    """Compare enthalpy changes with external work by accounting for fluxes at each face."""
    t,p=v[:14],v[14:]
    mass=[1+.08*(i%3) for i in range(10)]
    def face(a,env,b):
        return t[10+b]*(a-env)+t[12+b]*((a+.8)**4-(env+.8)**4)
    def flux(y,slot):
        potential=[a+.5*t[9]*a*a for a in y]
        edges=[-face(y[0],ambient[0],0)]
        edges.extend(t[j]*(potential[j]-potential[j+1]) for j in range(9))
        edges.append(face(y[9],ambient[1],1))
        heating=p[slot:slot+4]
        rates=[]
        for i in range(10):
            bank=0 if i<2 else 1 if i<5 else 2 if i<8 else 3
            watts=heating[bank]/(2 if bank in (0,3) else 3)
            rates.append((watts+edges[i]-edges[i+1])/mass[i])
        return rates,sum(heating)+edges[0]-edges[-1]
    y=initial
    sampled=[]
    net=0.
    work=[]
    for j in range(36):
        offset=4*(j//6)
        a,_=flux(y,offset)
        b,w=flux([u+.04*g for u,g in zip(y,a)],offset)
        y=[u+.08*g for u,g in zip(y,b)]
        net+=.08*w
        if j+1 in (3,9,18,27,36):
            sampled.extend(y)
            work.append(net)
    return sampled,work


def slab(q):
    _shape(q,("theta","initial","ambient","power"))
    t,i,b,p=(q[k] for k in ("theta","initial","ambient","power"))
    samples,jac=thermal.simulate(t,i,b,p,derivatives=True)
    col=_column(q,38)
    analytic=[row[col] for layer in jac for row in layer]
    lo=.01 if col<14 else 0.
    hi=(.8 if col==9 else .15 if col in (12,13) else 2.) if col<14 else 1.
    ref,fd,stats=_finite_check(t+p,col,lo,hi,lambda z:_direct_slab(z,i,b)[0],1e-4,analytic)
    _,work=_direct_slab(t+p,i,b)
    error=max(abs(x-y) for row,w in zip(samples,range(0,50,10)) for x,y in zip(row,ref[w:w+10]))
    balance=max(abs(math.fsum((1+.08*(j%3))*(r-i[j]) for j,r in enumerate(row))-a)
                for a,row in zip(work,samples))
    return dict(op="thermal",temperatures=samples,analytic=analytic,finite=fd,
                enthalpy_residual=balance,forward_error=error,
                consistent=max(error,balance)<1e-9 and stats["scaled_max"]<=1,**stats)


def _direct_spin(v,offset,rf):
    """An SU(2) first row (a,b) represents [[a,b],[-conj(b),conj(a)]]."""
    gain,detune,shift,skew,rho=v[:5]
    a,b=1+0j,0j
    memory=0j
    for x,y in zip(v[5::2],v[6::2]):
        memory=rho*memory+(1-rho)*complex(x,y)
        u,w=memory.real,memory.imag
        hx=rf*gain*(u+skew*w)
        hy=rf*gain*(w-.45*skew*u)
        hz=detune+offset+shift*(u*u+.8*w*w)
        r=math.hypot(hx,hy,hz)
        s=math.sin(.4*r)/r if r else .4
        m=complex(math.cos(.4*r),s*hx)
        n=complex(s*hy,s*hz)
        a,b=m*a-n*b.conjugate(),m*b+n*a.conjugate()
    return [a.real,a.imag,b.real,b.imag,memory.real,memory.imag]


def driven(q):
    _shape(q,("theta","pulse"),("offset","rf"))
    t,p=q["theta"],q["pulse"]
    offset,rf=q.get("offset",0),q.get("rf",1)
    r=spin.simulate(t,p,offset,rf,grad=True)
    state=r["state"]
    cols=r["dtheta"]+r["du"]
    col=_column(q,len(cols))
    lo,hi=(0.,1.) if col==4 else (-5.,5.)
    vals=t+[u for pair in p for u in pair]
    analytic=cols[col]
    ref,fd,stats=_finite_check(vals,col,lo,hi,lambda z:_direct_spin(z,offset,rf),1e-5,analytic,
                               atol=1e-6,rtol=3e-5)
    norm=abs(sum(x*x for x in state[:4])-1)
    tangent=max(abs(math.fsum(u*v for u,v in zip(state[:4],row))) for row in cols)
    err=max(abs(x-y) for x,y in zip(state,ref))
    return dict(op="spin",state=state,analytic=analytic,finite=fd,norm_residual=norm,
                tangent_residual=tangent,forward_error=err,
                consistent=max(err,norm)<1e-9 and tangent<1e-8 and stats["scaled_max"]<=1,**stats)


def _direct_flow(z,y):
    """Scalar relaxation with a signed quadratic root. No local parameter updates."""
    c=[z[j]*(1+.15*y*math.cos(math.tau*j/8))+.9 for j in range(24)]
    b=[.36+.12*math.sin(math.tau*j/12) for j in range(24)]
    u=[0.]*24
    for _ in range(128):
        old=u[:]
        for j in range(24):
            f=z[24+j]+.45*(u[j-1]+u[(j+1)%24])
            u[j]=2*f/(c[j]+math.sqrt(c[j]**2+4*b[j]*abs(f)))
        if max(abs(r-v) for r,v in zip(old,u))<1e-14:
            return u
    raise ArithmeticError("Independent steady solution unresolved.")


def steady(q):
    _shape(q,("a","pressure"),("y",))
    a,p,y=q["a"],q["pressure"],q.get("y",0.)
    result=flow.simulate(a,p,y,True)
    u=result["u"]
    col=_column(q,48)
    analytic=[row[col%24] for row in result['da' if col<24 else 'dp']]
    lo,hi=(.5,1.8) if col<24 else (-12.,12.)
    ref,fd,stats=_finite_check(a+p,col,lo,hi,lambda v:_direct_flow(v,y),2e-7,analytic,
                               atol=1e-6,rtol=2e-5)
    err=max(abs(t-s) for t,s in zip(u,ref))
    dissipation=math.fsum(a[j]*(1+.15*y*math.cos(j*math.pi/4))*v*v
                         +(.36+.12*math.sin(j*math.pi/6))*abs(v)**3
                         +.45*(v-u[j-1])**2 for j,v in enumerate(u))
    work=math.fsum(s*v for s,v in zip(u,p))
    return dict(op="flow",velocity=u,analytic=analytic,finite=fd,forward_error=err,
                work_residual=abs(dissipation-work),
                consistent=err<1e-10 and abs(dissipation-work)<1e-9 and stats["scaled_max"]<=1,**stats)


OPERATIONS={"wave":diffraction,"thermal":slab,"spin":driven,"flow":steady}
