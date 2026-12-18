"""PD01. Stateless open-chain retarded Green response for an explicit candidate."""
import math

SMOKE = ([0.0,0.0,0.0,0.0], 0, 0, 6)

def simulate(theta=SMOKE[0], defect=SMOKE[1], site=SMOKE[2], freq=SMOKE[3]):
    if type(theta) not in (list,tuple) or len(theta)!=4 or any(
            type(x) not in (float,int) or not -0.1<=x<=0.1 for x in theta):
        raise ValueError("four real coefficients in [-0.1,0.1]")
    if (type(defect)!=int or not 0<=defect<=11 or type(site)!=int or not 0<=site<=23
            or type(freq)!=int or not 2<=freq<=18):
        raise ValueError("invalid discrete index")
    z=complex(freq/10,0.055)
    den=z
    delta=[0j]*4
    for start,step in ((0,1),(23,-1)):
        g=1/z
        dg=[0j]*4
        for k in range(start,site,step):
            bond=min(k,k+step)
            i=bond//2
            if bond%2:
                t=1+0.06*math.cos(i*math.pi/6)
                basis=(0,0,0,0)
            else:
                basis=(1,(2*i-11)/11,math.cos(i*math.pi/3),math.sin(i*math.pi/3))
                t=1+sum(theta[b]*basis[b] for b in range(4))-0.17*(i==defect)
            shift=t*t*g
            ds=[t*t*dg[b]+2*t*basis[b]*g for b in range(4)]
            if k+step==site:
                den-=shift
                delta=[a+b for a,b in zip(delta,ds)]
            else:
                g=1/(z-shift)
                dg=[g*g*u for u in ds]
    y=1/den
    return [[y.real,y.imag]]+[[u.real,u.imag] for u in (q*y*y for q in delta)]

