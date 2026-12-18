"""Public Airy forward operator and reverse-mode derivatives. No study state."""
import math

def simulate(thickness,wavelength,angle,pol):
    if type(thickness) not in (tuple,list) or len(thickness)!=24 or pol not in ('s','p'):
        raise ValueError('24 layers and s or p required')
    if not all(type(t) in (float,int) and 0<=t<=1000 for t in thickness):
        raise ValueError('invalid thickness')
    if not (type(wavelength) in (int,float) and 350<=wavelength<=850 and
            type(angle) in (int,float) and 0<=angle<=60):
        raise ValueError('wavelength or angle out of range')
    q=math.sin(math.radians(angle))
    y=(550/wavelength)**2
    n=(1.,1.357+.023*y,2.227+.093*y,1.492+.028*y)
    h=[math.sqrt(v*v-q*q) for v in n]
    adm=h if pol=='s' else [v*v/r for v,r in zip(n,h)]
    a,b,c=[(u-v)/(u+v) for u,v in zip(adm,adm[1:])]
    slope=[4*math.pi*u/wavelength for u in h[1:3]]
    dr=[]
    z=c
    for j in range(23,-1,-1):
        f=(b if j%2 else -b) if j else a
        k=slope[j%2]
        x=thickness[j]*k
        p=complex(math.cos(x),math.sin(x))
        t=z*p
        den=1+f*t
        d=(1-f*f)/(den*den)
        dr.append((d*p,1j*k*d*t))
        z=(f+t)/den
    adj=2*z.conjugate()
    gradient=[]
    for mult,local in reversed(dr):
        gradient.append((adj*local).real)
        adj*=mult
    return abs(z)**2,gradient
