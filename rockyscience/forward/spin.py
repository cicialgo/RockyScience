"""One driven spin. All arguments are supplied by the caller."""
import math

def simulate(theta,pulse,offset=0.,rf=1.,grad=False):
    def valid(x):
        return type(x) in (int,float) and -5<=x<=5
    if (type(theta) not in (list,tuple) or len(theta)!=5 or not all(valid(x) for x in theta)
        or not 0<=theta[4]<1 or not valid(offset) or not valid(rf) or type(grad)!=bool
        or type(pulse) not in (list,tuple) or not 1<=len(pulse)<=40 or not all(
        type(u) in (tuple,list) and len(u)==2 and all(valid(x) for x in u) for u in pulse)):
        raise ValueError("invalid spin trial")
    def mul(a,b):
        w,x,y,z=a
        p,i,j,k=b
        return (w*p-x*i-y*j-z*k,w*i+x*p+y*k-z*j,w*j+y*p+z*i-x*k,w*k+z*p+x*j-y*i)
    g,delta,alpha,k,rho=theta
    gain=rf*g
    q=(1.,0.,0.,0.)
    a=b=0.
    steps=[]
    h=.40
    for u,v in pulse:
        da,db=a-u,b-v
        a=u+rho*da
        b=v+rho*db
        x=gain*(a+k*b)
        y=gain*(b-.45*k*a)
        z=delta+offset+alpha*(a*a+.8*b*b)
        r=math.sqrt(x*x+y*y+z*z)
        c=math.cos(h*r)
        s=math.sin(h*r)/r if r else h
        p=(c,s*x,s*y,s*z)
        if grad:
            t=(h*c-s)/(r*r) if r>.0001 else -h**3/3+h**5*r*r/30
            steps.append((q,p,x,y,z,a,b,da,db,s,t))
        q=mul(p,q)
    out={"state":list(q)+[a,b]}
    if not grad:return out
    tail=(1.,0.,0.,0.)
    dx=[0.]*6
    dy=[0.]*6
    dtheta=[[0.]*6 for i in range(5)]
    du=[]
    for q,p,x,y,z,a,b,da,db,s,t in reversed(steps):
        cols=[]
        for w,i,j,kz in ((x,s,0,0),(y,0,s,0),(z,0,0,s)):
            m=w*t
            dq=(-h*s*w,x*m+i,y*m+j,z*m+kz)
            cols.append(mul(mul(tail,dq),q))
        tail=mul(tail,p)
        dx=[rho*e for e in dx]
        dy=[rho*e for e in dy]
        if not du:dx[4]=dy[5]=1.
        for i,(px,py,pz) in enumerate(zip(*cols)):
            dx[i]+=gain*(px-.45*k*py)+2*alpha*a*pz
            dy[i]+=gain*(k*px+py)+1.6*alpha*b*pz
            dtheta[0][i]+=rf*((a+k*b)*px+(b-.45*k*a)*py)
            dtheta[1][i]+=pz
            dtheta[2][i]+=(a*a+.8*b*b)*pz
            dtheta[3][i]+=gain*(b*px-.45*a*py)
        for i in range(6):
            dtheta[4][i]+=da*dx[i]+db*dy[i]
        du.extend(([(1-rho)*e for e in dy],[(1-rho)*e for e in dx]))
    out["du"]=du[::-1]
    out["dtheta"]=dtheta
    return out

