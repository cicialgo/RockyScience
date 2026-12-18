"""Exact flight and collision cells for four elastic hard points in a channel."""
from fractions import Fraction as _F
from itertools import permutations as _perms

_COLL_X=(117,386,564,854)
_COLL_V=(37,-27,19,-32)


def _col_q(q):
    if (type(q)!=dict or set(q)!={'time','end'} or type(q['time'])!=int
            or q['time'] not in range(10,101,5) or type(q['end'])!=int
            or q['end'] not in (0,1)):
        raise ValueError('Use an observation time and an end index.')
    return q['time'],q['end']


def _col_pair(y):
    return [y.numerator,y.denominator]


def _col_flight(m,t,u,shift):
    # Positions throughout a free flight are (a+b*s+v*time)/d.
    p,r=shift.numerator,shift.denominator
    a,b,v,d=list(_COLL_X),[1,0,0,0],[x+u for x in _COLL_V],1
    lo=(-100,1)
    hi=(100,1)
    count=0
    hits=[0]*5
    while count<512:
        events=[]
        if v[0]<0:events.append((a[0],b[0],-v[0],0))
        for j in (1,2,3):
            if v[j-1]>v[j]:
                events.append((a[j]-a[j-1],b[j]-b[j-1],v[j-1]-v[j],j))
        if v[3]>0:events.append((1000*d-a[3],-b[3],v[3],4))
        events.append((t,0,1,5))
        # Extend the current event word to the right of any simultaneous event.
        A,B,D,I=events[0]
        for x,y,z,j in events[1:]:
            h=(x*D-A*z)*r+(y*D-B*z)*p
            if h<0 or h==0 and y*D<B*z:A,B,D,I=x,y,z,j
        for x,y,z,j in events:
            c,e=x*D-A*z,B*z-y*D
            if e>0 and c*hi[1]<e*hi[0]:hi=(c,e)
            elif e<0 and c*lo[1]<e*lo[0]:lo=(-c,-e)
        if I==5:break
        count+=1
        hits[I]+=1
        if I==0 or I==4:
            k=0 if I==0 else 3
            a[k]=(0 if I==0 else 2000*d)-a[k]
            b[k]=-b[k]
            v[k]=-v[k]
        else:
            l,j=I-1,I
            f=m[l]+m[j]
            for vec in (a,b,v):
                e=vec[j]-vec[l]
                for k in range(4):vec[k]*=f
                vec[l]+=2*m[j]*e
                vec[j]-=2*m[l]*e
            d*=f
    else:raise ArithmeticError('Collision count exceeded.')
    x=[_F((x+t*w)*r+y*p,d*r) for x,y,w in zip(a,b,v)]
    vel=[_F(w,d) for w in v]
    return x,vel,_F(*lo),_F(*hi),hits,[_F(w,d) for w in b]


def simulate(masses,time,drift=0,shift=0):
    if (type(masses) not in (tuple,list) or len(masses)!=4 or
            any(type(m)!=int or not 1<=m<=8 for m in masses) or
            type(time)!=int or not 0<=time<=120 or type(drift)!=int or abs(drift)>10):
        raise ValueError('Invalid masses, horizon or drift.')
    if type(shift)==int:shift=[shift,1]
    if (type(shift) not in (tuple,list) or len(shift)!=2 or
            any(type(q)!=int or q.bit_length()>2048 for q in shift) or shift[1]<=0):
        raise ValueError('Invalid rational shift.')
    s=_F(*shift)
    if not -100<=s<100:raise ValueError('Shift outside channel preparation range.')
    x,v,lo,hi,hits,deriv=_col_flight(masses,time,drift,s)
    return {'x':list(map(_col_pair,x)),'v':list(map(_col_pair,v)),
            'cell':[_col_pair(lo),_col_pair(hi)],'counts':hits,'dx':list(map(_col_pair,deriv))}


def _col_masses():
    return [m for h in (5,6) for m in _perms((1,2,3,h))]


def _col_read(m,t,e):
    x=_col_flight(m,t,0,_F(0))[0]
    gap=x[0] if not e else 1000-x[3]
    return min(3,int(gap//100))


def preview(queries):
    if type(queries)!=list or len(queries)>3:raise ValueError('At most three observations.')
    plan=[_col_q(q) for q in queries]
    if any(a[0]>=b[0] for a,b in zip(plan,plan[1:])):raise ValueError('Times must increase.')
    bins={}
    for m in _col_masses():
        key=tuple(_col_read(m,t,e) for t,e in plan)
        bins[key]=bins.get(key,0)+1
    return {'occupied':len(bins),'largest':max(bins.values()),
            'unresolved_pairs':sum(n*(n-1)//2 for n in bins.values())}
