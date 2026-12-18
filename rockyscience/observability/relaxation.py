"""Real spectral moments and uniform polynomial residual diagnostics."""
import math

def _rs_moment(x,d):
    a,b=1.,x
    for _ in range(d):a,b=b,2*x*b-a
    return a

def _rs_query(q):
    if type(q)!=dict or set(q)!={'lag'} or type(q['lag'])!=int or not 1<=q['lag']<=12:
        raise ValueError('Use one integer lag from 1 through 12.')
    return q['lag']

def _rs_p(n):
    s=[[1.],[0.,1.]]
    for d in range(2,n+1):
        row=[0.]+[2*v for v in s[-1]]
        for j,v in enumerate(s[-2]):row[j]-=v
        s.append(row)
    return s[:n+1]

def _rs_eval(c,x):
    y=0
    for a in c[::-1]:y=y*x+a
    return y

def _rs_roots(c):
    while c and c[-1]==0:c=c[:-1]
    if len(c)<=1:return []
    if len(c)==2:
        r=-c[0]/c[1]
        return [r] if -1<r<1 else []
    cuts=[-1.]+_rs_roots([i*c[i] for i in range(1,len(c))])+[1.]
    points=[]
    for a,b in zip(cuts,cuts[1:]):
        y=_rs_eval(c,a)
        if y==0 and a!=-1.:points.append(a)
        if y*_rs_eval(c,b)>=0:continue
        for _ in range(58):
            m=(a+b)/2
            if y*_rs_eval(c,m)>0:a=m
            else:b=m
        points.append((a+b)/2)
    return points

def simulate(x,coeffs,center=.23,width=.38):
    if (type(x) not in (int,float) or not -1<=x<=1 or type(coeffs)!=list or not 1<=len(coeffs)<=13 or
        any(type(t) not in (int,float) or not -50<=t<=50 for t in coeffs) or
        type(center) not in (int,float) or not -1<=center<=1 or
        type(width) not in (int,float) or not .01<=width<=2):raise ValueError("invalid spectrum")
    p=[-width*width]+[0.]*(len(coeffs)+1)
    for a,t in zip(coeffs,_rs_p(len(coeffs)-1)):
        for j,c in enumerate(t):
            for k,v in enumerate([center*center+width*width,-2*center,1.]):p[j+k]+=a*c*v
    critical=[-1.,1.]+_rs_roots([i*p[i] for i in range(1,len(p))])
    values=[(_rs_eval(p,y),y) for y in critical]
    return dict(signal=width**2/((x-center)**2+width**2),moments=[_rs_moment(x,i) for i in range(13)],
                minimum=min(values),maximum=max(values))

def preview(queries):
    if type(queries)!=list or len(queries)>7:raise ValueError('plan')
    ds=[_rs_query(q) for q in queries]
    if len(set(ds))!=len(ds):raise ValueError('repeat')
    def omitted(k):
        if k in ds:return 0
        z=.23+.38j
        a=(z*z-1)**.5
        return -.76*((z-a)**k/a).imag
    return dict(covered=len(ds),unmeasured_harmonics=[round(omitted(k),10) for k in range(1,13)])
