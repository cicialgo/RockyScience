"""Second modular calculation via symmetric differences of the entire camera.

Different prime, different values and blurs, a sixth root, an independently
chosen square root of -1 and full rectangular elimination without a gauge slice.
"""
from itertools import product, combinations
from math import isqrt
import json

p = 99961
if (p-1)%12 or any(p%d == 0 for d in range(2,isqrt(p)+1)):
    raise ArithmeticError("Bad modulus")
i = next(k for k in range(p) if (k*k+1)%p == 0)
root = next(k for k in range(p) if (k*k-k+1)%p == 0)
half = pow(2,-1,p)
scale = pow(36,-1,p)
horizontal, vertical = pow(25,-1,p),pow(20,-1,p)
sites = tuple(product(range(4),repeat=2))
detector = tuple(product(range(6),repeat=2))
masked = {(0,0),(0,1),(0,5),(1,0),(5,0)}
basis = [[pow(root,-(a*r+b*s),p) for a,b in sites] for r,s in detector]
dual = [[pow(root,a*r+b*s,p) for a,b in sites] for r,s in detector]


def phasors(t):
    a,b = pow(17,t+1,p),pow(53,t+9,p)
    return ((a+i*b)%p,(a-i*b)%p)


def image(wave,h,v):
    a,b = zip(*wave)
    y = {}
    for k,point in enumerate(detector):
        f = sum(c*x for c,x in zip(basis[k],a))
        g = sum(c*x for c,x in zip(dual[k],b))
        y[point] = f*g*scale%p
    return [((1-2*h-2*v)*y[r,s] + h*(y[r,(s+1)%6]+y[r,(s-1)%6])
             + v*(y[(r+1)%6,s]+y[(r-1)%6,s]))%p for r,s in detector if (r,s) not in masked]


def delta(a,b):
    return [(u-v)*half%p for u,v in zip(a,b)]


def matrix(x,y):
    rows = [[0]*106 for _ in range(31)]
    specimen = [6*(a+x)+b+y for a,b in sites]
    output = []
    for j,k in enumerate(specimen):
        t,s = phasors(k)
        u,v = phasors(j+36)
        output.append((t*u%p,s*v%p))

    def evaluate(j,u,v):
        w = output[:]
        w[j] = (w[j][0]*(1+u)%p,w[j][1]*(1+v)%p)
        return image(w,horizontal,vertical)

    # Each exit-site perturbation sweeps a line through the complex wave.
    # Intensity on that line is quadratic, so the centered difference is exact.
    for j,k in enumerate(specimen):
        for offset,a,b in [(0,1,1),(52,i,-i)]:
            d = delta(evaluate(j,a,b),evaluate(j,-a,-b))
            for row,q in zip(rows,d):
                row[k+offset]=row[36+j+offset]=q
    for col,h,v in [(104,1,0),(105,0,1)]:
        d = delta(image(output,horizontal+h,vertical+v),
                  image(output,horizontal-h,vertical-v))
        for row,q in zip(rows,d):
            row[col]=q
    return rows


def rectangular_rank(rows):
    pivots = {}
    for r in rows:
        v = r[:]
        for j in reversed(range(106)):
            if v[j]:
                if j in pivots:
                    v = [(a-v[j]*b)%p for a,b in zip(v,pivots[j])]
                else:
                    c = pow(v[j],-1,p)
                    pivots[j] = [c*a%p for a in v]
                    break
    return len(pivots)


def main():
    blocks = {k:matrix(*k) for k in product(range(3),repeat=2)}
    result = []
    for six in combinations(blocks,6):
        if not set(product((0,2),repeat=2)) <= set(six):
            continue
        rank = rectangular_rank([r for k in six for r in blocks[k]])
        parity = len({(x%2,y%2) for x,y in six}) == 3
        if (rank==101) != parity or rank>101:
            raise ArithmeticError("Unexpected rank")
        result.append(rank)
    if len(result)!=10 or result.count(101)!=8:
        raise ArithmeticError("Incomplete support audit")
    return dict(prime=p, square_root_minus_one=i, sixth_root=root,
                four_corners_and_two_more=sorted(result))


if __name__ == '__main__':
    print(json.dumps(main(),indent=2))
