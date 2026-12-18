"""Lossless, dispersive birefringent films. Forward calculations use public constants."""
import math
import itertools
import functools

_WAVE_FILMS=((742,12,1.49,1.82,.015,.041),(1261,47,1.83,1.56,.037,.029),
             (899,91,1.52,1.67,.011,.034),(1583,133,2.10,1.81,.048,.023),
             (988,173,1.71,2.04,.042,.052))
_WAVE_PORTS=((1,0),(0,1),(1,1),(1,-1),(1,1j),(1,-1j))
_WAVE_SOURCES=((0,2),(4,1),(2,5),(3,4),(1,3),(5,0))


def _wave_query(q):
    if (type(q) is not dict or set(q)!={"channel"} or type(q["channel"]) is not int
        or not 0<=q["channel"]<18):
        raise ValueError("Use channel 0..17.")
    return q["channel"]


@functools.lru_cache(maxsize=256)
def _wave_film(w,j):
    d,angle,u,v,a,b=_WAVE_FILMS[j]
    c,s=math.cos(math.radians(angle)),math.sin(math.radians(angle))
    out=[]
    for n in (u+a*((600/w)**2-1),v+b*((600/w)**2-1)):
        x=math.tau*d*n/w
        sn=-1j*math.sin(x)
        out.append((math.cos(x),sn/n,sn*n))
    return c,s,out[0],out[1]


def _wave_port(p):
    x,y=_WAVE_PORTS[p]
    r=math.sqrt(abs(x)**2+abs(y)**2)
    return x/r,y/r


def _wave_point(order,w,p,q):
    def transfer(x,y):
        u,v=1.46*x,1.46*y
        for j in reversed(order):
            c,s,(a,b,f),(d,e,g)=_wave_film(w,j)
            r,t=c*x+s*y,c*y-s*x
            h,k=c*u+s*v,c*v-s*u
            r,t,h,k=a*r+b*h,d*t+e*k,f*r+a*h,g*t+d*k
            x,y,u,v=c*r-s*t,s*r+c*t,c*h-s*k,s*h+c*k
        return x+u,y+v,x,y
    a,c,e,g=transfer(1,0)
    b,d,f,h=transfer(0,1)
    u,v=_wave_port(p)
    z=2/(a*d-c*b)
    x,y=(d*u-b*v)*z,(a*v-c*u)*z
    r,t=e*x+f*y-u,g*x+h*y-v
    l,m=_wave_port(q)
    cross=x.conjugate()*y
    return (1.46*abs(l.conjugate()*x+m.conjugate()*y)**2,abs(r)**2+abs(t)**2,
            1.46*(abs(x)**2+abs(y)**2),1.46*(abs(x)**2-abs(y)**2),
            2.92*cross.real,2.92*cross.imag)


def simulate(order,w,p,q):
    """Spectral averaging of three mutually incoherent spectral lines."""
    if (type(order) not in (tuple,list) or len(order)!=5 or
        any(type(j) is not int for j in order) or sorted(order)!=[0,1,2,3,4] or
        type(w) not in (int,float) or not 400<=w<=900 or
        any(type(j) is not int or not 0<=j<=5 for j in (p,q))):
        raise ValueError("Supply a permutation of 0..4, wavelength 400..900 and port indices 0..5.")
    rows=[_wave_point(order,w+j,p,q) for j in (-3,0,3)]
    power,reflection,*stokes=[(a+2*b+c)*.25 for a,b,c in zip(*rows)]
    return dict(power=power,reflection=reflection,stokes=stokes)


def _wave_settings(i):
    return (437+21*i, *_WAVE_SOURCES[i%6])


@functools.lru_cache(maxsize=18)
def _wave_line(i):
    return tuple(round(1.e8*simulate(order,*_wave_settings(i))["power"])
                 for order in itertools.permutations(range(5)))


@functools.lru_cache(maxsize=18)
def _wave_bins(i):
    out=[]
    for value in _wave_line(i):
        intervals=[]
        a=8000
        while a<=12000:
            code=16*value*a//10**12
            b=min(12000,((code+1)*10**12-1)//(16*value)) if value else 12000
            intervals.append((code,a,b))
            a=b+1
        out.append(intervals)
    return out


def preview(queries):
    """Histogram summaries of ambiguities in a supplied calibration design."""
    if type(queries) is not list or len(queries)>5:
        raise ValueError("Supply up to five requests.")
    ids=[_wave_query(q) for q in queries]
    if len(ids)!=len(set(ids)):raise ValueError("Duplicate optical channel.")
    groups=[[(j,8000,12000) for j in range(120)]]
    for i in ids:
        next_groups=[]
        bins=_wave_bins(i)
        for candidates in groups:
            buckets={}
            for j,lo,hi in candidates:
                for code,a,b in bins[j]:
                    if a<=hi and b>=lo:
                        buckets.setdefault(code,[]).append((j,max(lo,a),min(hi,b)))
            next_groups.extend(opts for opts in buckets.values() if len(opts)>1)
        groups=next_groups
    return dict(ambiguous_signatures=len(groups),
                peak_multiplicity=max([1]+[len(opts) for opts in groups]))
