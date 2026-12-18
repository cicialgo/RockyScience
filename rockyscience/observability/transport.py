"""Passive tracer in a directed pore network. Rows are launch sites."""
import math
from functools import lru_cache


def _pt_setting(q):
    if type(q) is not dict or q.keys()!={"scan"} or type(q["scan"]) is not int or not 0<=q["scan"]<36:
        raise ValueError("Use an integer scan ID from 0 to 35.")
    return q["scan"]


@lru_cache(maxsize=40)
def _pt_evolve(t,a,b):
    exits=[]
    for i in range(12):
        r,c=divmod(i,4)
        row=[]
        for j in range(12):
            s,d=divmod(j,4)
            if abs(r-s)+abs(c-d)==1:
                base=(.65 if c!=d else .24)*(1+.08*((3*min(i,j)+max(i,j))%5))
                row.append((j,base*math.exp((a*(d-c)+b*(s-r))/2)))
        if c==0:
            row.append((12,.7*math.exp(-a/2)))
        if c==3:
            row.append((13+r,.95*math.exp(a/2)))
        exits.append(row)
    exits.extend([[] for _ in range(4)])
    scale=max(sum(rate for _,rate in row) for row in exits)
    chain=[]
    for i,row in enumerate(exits):
        terms=[(j,v/scale) for j,v in row]
        chain.append(terms+[(i,1-sum(v for j,v in terms))])
    z=t*scale
    w=math.exp(-z)
    out=[[0.]*16 for _ in range(12)]
    current=[[float(i==j) for j in range(16)] for i in range(12)]
    for k in range(220):
        for row,sums in zip(current,out):
            for j,x in enumerate(row):
                sums[j]+=w*x
        if k>z and w<1e-18:
            break
        w*=z/(k+1)
        for h,row in enumerate(current):
            new=[0.]*16
            for x,edges in zip(row,chain):
                for j,p in edges:
                    new[j]+=x*p
            current[h]=new
    return tuple(tuple(r) for r in out)


def simulate(t,a,b):
    if (any(type(v) not in (int,float) for v in (t,a,b)) or not 0<=t<=6
            or not -1.5<=a<=1.5 or not -1.5<=b<=1.5):
        raise ValueError("Use time in [0,6] and both drives in [-1.5,1.5].")
    return [list(r) for r in _pt_evolve(float(t),float(a),float(b))]


def _pt_rows(d):
    t,a,b=((.22,-.65,.3),(.75,.9,-.35),(1.6,.15,.1))[d//12]
    mat=simulate(t,a,b)
    return [[r[j] for r in mat] for j in (d%12,(d+4)%12)]


def preview(queries):
    if type(queries) is not list or len(queries)>6:
        raise ValueError("Use a list of at most six scan requests.")
    ids=[_pt_setting(q) for q in queries]
    if len(set(ids))!=len(ids):
        raise ValueError("Repeat setting.")
    mat=[[x-r[-1] for x in r[:11]]+[1.] for d in ids for r in _pt_rows(d)]
    for j,row in enumerate(mat):
        row.extend(float(k==j) for k in range(len(mat)))
    piv=[]
    n=0
    for j in range(12):
        if n==len(mat):
            break
        k=max(range(n,len(mat)),key=lambda i:abs(mat[i][j]))
        if abs(mat[k][j])<1e-10:
            continue
        mat[n],mat[k]=mat[k],mat[n]
        pivot=mat[n][j]
        piv.append(abs(pivot))
        basis=[v/pivot for v in mat[n]]
        mat[n]=basis
        for i,row in enumerate(mat):
            if i!=n:
                mat[i]=[v-row[j]*w for v,w in zip(row,basis)]
        n+=1
    amp=None
    if n==12:
        inverse=[row[12:] for row in mat[:11]]
        inverse.append([-sum(col) for col in zip(*inverse)])
        amp=max(sum(map(abs,row)) for row in inverse)
    return {"rows":len(mat),"mass_gain":amp,"distinct_sensors":len({j for d in ids for j in (d%12,(d+4)%12)}),
            "rank":n,"nullity":12-n,"pivot_ratio":min(piv)/max(piv) if n else None}
