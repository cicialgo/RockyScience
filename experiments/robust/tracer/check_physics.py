"""Bound each transition probability independently by positive matrix terms."""
from decimal import Decimal as D, localcontext, ROUND_FLOOR
from fractions import Fraction as F


def check(rows, t, a, b, tolerance):
    # All arguments to Decimal are strings, integers or exact decimals.
    # Verify the public floating point rows against independent lower bounds.
    with localcontext() as ctx:
        ctx.prec = 48
        ctx.rounding = ROUND_FLOOR
        rate = D(5)
        z = D(t)*rate
        jump = [[D(0)]*16 for _ in range(16)]
        for i in range(16):
            if i >= 12:
                jump[i][i] = D(1)
                continue
            r,c = divmod(i,4)
            edges = []
            for offset,ok,drive,h in ((1,c<3,D(a),'.65'),(-1,c>0,-D(a),'.65'),
                                       (4,r<2,D(b),'.24'),(-4,r>0,-D(b),'.24')):
                if ok:
                    j = i+offset
                    base = D(h)*(1+D('.08')*((3*min(i,j)+max(i,j))%5))
                    edges.append((j,base,drive))
            if c==0:
                edges.append((12,D('.7'),-D(a)))
            if c==3:
                edges.append((13+r,D('.95'),D(a)))
            diag = D(1)
            for j,base,drive in edges:
                # exp is correctly rounded to nearest. Enclose it on both sides.
                f = (drive/2).exp()
                jump[i][j] = base*f.next_minus()/rate
                # Round negative rates down to bound the diagonal from below.
                diag += (-base)*f.next_plus()/rate
            assert diag>=0
            jump[i][i] = diag

        # Accumulate from each initial pore. Discarding the tail preserves a
        # lower bound, and row conservation bounds the entire discarded mass.
        lower = [[D(0)]*16 for _ in range(12)]
        initial = (-z).exp().next_minus()
        power = [[initial if i==j else D(0) for j in range(16)] for i in range(12)]
        outgoing = [[(j,p) for j,p in enumerate(row) if p] for row in jump]
        for n in range(85):
            for i,vector in enumerate(power):
                nxt = [D(0)]*16
                for h,v in enumerate(vector):
                    lower[i][h] += v
                    for j,p in outgoing[h]:
                        nxt[j] += v*p*z/(n+1)
                power[i] = nxt

        assert len(rows)==12
        for expected,actual in zip(lower,rows,strict=True):
            lo = list(map(F,expected))
            deficit = 1-sum(lo)
            assert 0<=deficit<F(1,10**20)
            for x,p in zip(actual,lo,strict=True):
                assert p+deficit-tolerance <= F(x) <= p+tolerance
