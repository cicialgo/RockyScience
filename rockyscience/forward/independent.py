"""Independent physical checks for prescribed hypotheses. Pure standard-library arithmetic."""
import math


def _physical_chain(theta, defect, site, freq):
    """Solve (zI-H)x=e_site using complex elimination with partial pivoting."""
    z=complex(freq/10, .055)
    width=24
    rows=[[0j]*(width+1) for _ in range(width)]
    for j,row in enumerate(rows):
        row[j]=z
    rows[site][-1]=1+0j
    for j in range(width-1):
        i=j//2
        if j%2==0:
            a,b,c,d=theta
            hopping=(1+a+b*(i/5.5-1)+c*math.cos(math.tau*i/6)
                     +d*math.sin(math.tau*i/6)-.17*(i==defect))
        else:
            hopping=1+.06*math.cos(math.tau*i/12)
        rows[j][j+1]=rows[j+1][j]=-hopping
    for j in range(width):
        p=max(range(j,width),key=lambda k:abs(rows[k][j]))
        rows[j],rows[p]=rows[p],rows[j]
        pivot=rows[j]
        for m in range(j+1,width):
            current=rows[m]
            if current[j]==0:
                continue
            ratio=current[j]/pivot[j]
            for k in range(j+1,width+1):
                current[k]-=ratio*pivot[k]
    x=[0j]*width
    for j in reversed(range(width)):
        row=rows[j]
        x[j]=(row[-1]-sum(row[k]*x[k] for k in range(j+1,width)))/row[j]
    return x[site], .055*math.fsum(abs(a)**2 for a in x)


def _physical_stack(thickness, wavelength, angle, pol):
    """Propagate [field,flux] from substrate to incident medium using layer matrices."""
    sine=math.sin(math.pi*angle/180)
    scale=302500/(wavelength*wavelength)
    def layer(n):
        h=math.sqrt(n**2-sine**2)
        return h,(h if pol=="s" else n*n/h)
    air=layer(1)[1]
    glass=layer(1.492+.028*scale)[1]
    films=[layer(1.357+.023*scale),layer(2.227+.093*scale)]
    field,flux=1+0j,complex(glass,0)
    for j in reversed(range(24)):
        h,Y=films[j%2]
        phase=math.tau*h*thickness[j]/wavelength
        c,s=math.cos(phase),1j*math.sin(phase)
        field,flux=c*field+s*flux/Y, s*Y*field+c*flux
    den=air*field+flux
    return abs((air*field-flux)/den)**2, (glass/air)*abs(2*air/den)**2


def _finite(eval_at, values, i, center, h, direction):
    """Centered fourth order or fourth order in the permitted direction at a boundary."""
    if direction:
        weights=[(k*direction,c*direction) for k,c in enumerate((48,-36,16,-3),1)]
    else:
        weights=((-2,1),(-1,-8),(1,8),(2,-1))
    result=0
    for k,c in weights:
        point=values.copy()
        point[i]+=k*h
        result+=c*(eval_at(point)[0]-center)
    return result/(12*h)


def _audit(eval_at, values, lo, hi, step, analytic, base, atol, rtol):
    """The analytic derivative never enters the perturbation calculation."""
    if len(analytic)!=len(values):
        raise ValueError("Unexpected derivative count.")
    finite=[]
    discrepancy=[]
    changes=[]
    scaled=[]
    one_sided=[]
    for i,(x,g) in enumerate(zip(values,analytic)):
        sign=1 if x-2*step<lo else -1 if x+2*step>hi else 0
        if sign:
            one_sided.append(i)
        coarse=_finite(eval_at,values,i,base,step,sign)
        fine=_finite(eval_at,values,i,base,step/2,sign)
        finite.append(fine)
        discrepancy.append(abs(fine-g))
        changes.append(abs(fine-coarse))
        scale=atol+rtol*max(abs(fine),abs(g))
        scaled.append(max(changes[-1],discrepancy[-1])/scale)
    if not all(map(math.isfinite,scaled+changes+discrepancy)):
        raise ValueError("Nonfinite derivative.")
    stats=dict(derivative_max=max(discrepancy),step_difference_max=max(changes),
               step=step,fine_step=step/2,one_sided=one_sided,
               worst_scaled_index=scaled.index(max(scaled)),scaled_max=max(scaled))
    return finite,stats


def chain(params, defect, site, freq, kernel):
    raw=kernel(params,defect,site,freq)
    if len(raw)!=5 or any(len(r)!=2 for r in raw):
        raise ValueError("Unexpected chain response.")
    green,*grad=[complex(a,b) for a,b in raw]
    evaluate=lambda x:_physical_chain(x,defect,site,freq)
    base,weight=evaluate(params)
    finite,stats=_audit(evaluate,params,-.1,.1,4e-5,grad,base,2e-8,2e-7)
    model_error=abs(green-base)
    balance=abs(green.imag+weight)
    return dict(op="topology",green_re_im=raw[0],analytic_re_im=raw[1:],
                finite_re_im=[[v.real,v.imag] for v in finite],
                forward_error=model_error,spectral_residual=balance,
                consistent=(model_error<=2e-11 and balance<=2e-11
                            and green.imag<0 and stats["scaled_max"]<=1),**stats)


def stack(thickness, wavelength, angle, pol, kernel):
    R,grad=kernel(thickness,wavelength,angle,pol)
    evaluate=lambda x:_physical_stack(x,wavelength,angle,pol)
    base,T=evaluate(thickness)
    finite,stats=_audit(evaluate,thickness,0.,1000.,.004,grad,base,2e-9,2e-6)
    balance=abs(R+T-1)
    model_error=abs(R-base)
    return dict(op="optical",reflectance=R,transmittance=T,
                analytic_per_nm=grad,finite_per_nm=finite,
                forward_error=model_error,flux_residual=balance,
                consistent=(model_error<=2e-10 and balance<=2e-10
                            and 0<=R<=1+2e-10 and stats["scaled_max"]<=1),**stats)
