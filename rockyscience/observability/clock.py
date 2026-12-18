"""Dissipative Ramsey readout and unnormalized filtering for a finite ensemble."""
import math

def _ck_prob(j,b,d):
    if any(type(x) is not int or x<0 or x>=n for x,n in ((j,7),(b,3),(d,10))):
        raise ValueError("Invalid frequency, drive or experiment.")
    t=[0.8,1.7,2.9,4.3,6.2][d//2]
    delta=.44*(j-3)
    rate=2.9*(1+.085*(b-1))
    norm=math.hypot(delta,rate)
    a,h=rate/norm,delta/norm
    angle=norm*math.pi/5.8
    c,s=math.cos(angle),math.sin(angle)
    x,y,z=0.,0.,1.
    for phase in (0., (d%2)*math.pi/2+.17*t):
        u,v=a*math.cos(phase),a*math.sin(phase)
        w=(1-c)*(x*u+y*v+z*h)
        x,y,z=c*x+s*(v*z-h*y)+w*u,c*y+s*(h*x-u*z)+w*v,c*z+s*(u*y-v*x)+w*h
        if phase==0:
            r=math.exp(-.095*t)
            C,S=r*math.cos(delta*t),r*math.sin(delta*t)
            x,y=C*x-S*y,S*x+C*y
    return math.floor(32*(1+.92*z)+.5)

def simulate(j,b,d):
    """Numerator out of 64 for a fresh bit."""
    return _ck_prob(j,b,d)

def _ck_index(query):
    if (type(query)!=dict or set(query)!={'pulse'} or
        type(query['pulse'])!=int or not 0<=query['pulse']<10):
        raise ValueError('Use an integer pulse ID 0-9.')
    return query['pulse']

def preview(queries):
    if type(queries)!=list or len(queries)>5:raise ValueError('plan')
    ds=[_ck_index(q) for q in queries]
    if len(set(ds))!=len(ds):raise ValueError('duplicate')
    profiles=[[simulate(j,b,d) for d in ds] for j in range(7) for b in range(3)]
    def affinity(x,y):
        return math.prod((math.sqrt(p*q)+math.sqrt((64-p)*(64-q)))/64 for p,q in zip(x,y))
    return dict(distinct_profiles=len(set(map(tuple,profiles))),
        worst_cross_frequency_affinity=max(affinity(x,y) for i,x in enumerate(profiles)
        for k,y in enumerate(profiles) if i//3!=k//3))
