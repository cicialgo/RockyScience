"""Second calculation by exact arrowhead determinants and decision-tree recursion."""
from collections import Counter, defaultdict
from itertools import permutations, combinations, product
from pathlib import Path
import csv
import sys
D=Path(__file__).resolve().parent

def check(ok, reason):
    if not ok:raise RuntimeError(reason)
def mul(u,v):
    x,y=u
    a,b=v
    return x*a-y*b,x*b+y*a
def formula(order,j,scale):
    f=9+3*(j%3)
    profile=('000000','012345','543210','251403','304152')[j//3]
    base=(12500-150*f*f,180*f)
    block=(1,0)
    other=(0,0)
    for tag,n in zip(order,profile):
        m,c,k=((50,10,54),(58,11,88),(65,12,144),(72,13,72),(83,14,120),(92,15,183))[tag]
        spring=k*100,c*10*f
        diag=spring[0]-(m+8*int(n))*f*f,spring[1]
        base=base[0]+spring[0],base[1]+spring[1]
        x,y=mul(other,diag)
        v,w=mul(mul(spring,spring),block)
        other=x+v,y+w
        block=mul(block,diag)
    x,y=mul(base,block)
    x-=other[0]
    y-=other[1]
    den=x*x+y*y
    def quantize(t):
        q,r=divmod(t*4000*scale,den)
        return q+int(2*r>den or (2*r==den and q%2))
    return tuple(map(quantize,mul(block,(x,-y))))

def matrix(scale=500,channels='both'):
    offsets=list(product(*[(-1,0,1) if channels in ('both',c) else (0,) for c in ['real','imaginary']]))
    orders=list(permutations(range(6)))
    plain=[[formula(p,i,scale) for p in orders] for i in range(15)]
    return [[(x+u,y+v) for x,y in row for u,v in offsets] for row in plain]

def part(pop,col):
    g=defaultdict(list)
    for i in pop:g[col[i]].append(i)
    return g
def score(pop,cols):
    if len(pop)==1:return 1
    counts=Counter(zip(*([col[i] for i in pop] for col in cols)))
    return sum(x==1 for x in counts.values())
def policy(data,blocks):
    n=len(data[0])
    def search(pop,available,rest):
        if len(pop)==1:return 1
        top=0
        for group in combinations(available,rest[0]):
            cols=[data[j] for j in group]
            if len(rest)==1:
                got=score(pop,cols)
            else:
                g=defaultdict(list)
                for i in pop:g[tuple(row[i] for row in cols)].append(i)
                keep=tuple(j for j in available if j not in group)
                got=sum(search(branch,keep,rest[1:]) for branch in g.values())
            if got==len(pop):return got
            top=max(top,got)
        return top
    return search(range(n),tuple(range(len(data))),blocks)

def self_test():
    # All observations equal or a single perfect read. Coarse and fine limiting cases.
    for mode in [(3,),(1,2),(2,1),(1,1,1)]:
        check(policy([[0,0,0]]*4,mode)==0,'identical')
        check(policy([[0,0,0]]*4+[[0,1,2]],mode)==3,'injective')
    with (D/'results.csv').open(newline='') as f:
        rows=list(csv.DictReader(f))
    check(len(rows)==12 and len({(r['width'],r['channels']) for r in rows})==12,'coverage')
    sys.path.insert(0,str(D))
    import timing
    grid=timing.grid()
    for r in rows:
        if r['width']!='0.002':continue
        channel=r['channels']
        data=matrix(500,channel)
        check(timing.readings(grid,500,channel)==data,'independent binning')
        answers=[]
        for mode,label in [((3,),'fixed'),((1,2),'early'),((2,1),'late'),((1,1,1),'sequential')]:
            n=policy(data,mode)
            check(n==int(r[label]),(mode,n,r[label]))
            answers.append(n)
        check(answers[0]=={'known':575,'real':1721,'imaginary':1721,'both':5151}[channel],'historical optimum')
        print(channel,*answers,flush=True)
if __name__=='__main__':self_test()
