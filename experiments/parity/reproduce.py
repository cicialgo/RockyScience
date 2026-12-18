"""Exact support-count and incidence-rank audit for blind 6 by 6 scanning diffraction.

The calculation uses integer arithmetic throughout, including rank over Q.
It needs no optical model, specimen, inverse solver or measurement record.
"""
from collections import Counter
from fractions import Fraction
from itertools import combinations, product
from math import comb, gcd
import json


SIDE, TILE, PLANES = 6, 4, 7
OFFSETS = tuple(product(range(SIDE - TILE + 1), repeat=2))
CORNERS = frozenset(product((0, SIDE - TILE), repeat=2))
CODES = ((1,0), (0,1), (1,1))


def check(ok):
    if not ok:
        raise ArithmeticError("Inconsistent counting or rank check")


def rank(rows):
    # Integer elimination without division by a pivot. Primitive scaling by gcd
    # keeps coefficients small. Every operation preserves rank over the rationals.
    basis = {}
    for row in rows:
        a = row[:]
        for j in range(len(a)):
            if not a[j]:
                continue
            if j not in basis:
                basis[j] = a
                break
            b = basis[j]
            d = gcd(a[j], b[j])
            p, q = b[j] // d, a[j] // d
            a = [p*x - q*y for x, y in zip(a, b)]
    return len(basis)


def incidence(offsets):
    # A hypothetical detector observes all exit log amplitudes and phase
    # differences relative to the first site of each exposure.
    amplitude, phase = [], []
    for x,y in offsets:
        block = []
        for u,v in product(range(TILE), repeat=2):
            o = SIDE*(x+u) + y+v
            p = SIDE**2 + TILE*u + v
            a = [0]*(SIDE**2 + TILE**2)
            a[o] = a[p] = 1
            block.append(a)
        amplitude.extend(block)
        phase.extend([x-y for x,y in zip(row,block[0])] for row in block[1:])
    return amplitude, phase


def ambiguity(support, rows):
    # Test all three parity characters by exact multiplication with the
    # incidence matrix. They are independent of the constant scaling gauge.
    count = 0
    for a,b in CODES:
        signs = [(-1)**(a*i+b*j) for i,j in product(range(SIDE),repeat=2)]
        signs += [-(-1)**(a*i+b*j) for i,j in product(range(TILE),repeat=2)]
        null = all(sum(x*y for x,y in zip(row,signs))==0 for row in rows)
        check(null == all((a*i+b*j)%2==0 for i,j in support))
        count += int(null)
    return count


def multiplicity(m,n):
    # Pick n distinct offset-plane pairs with exactly m specified offsets in use.
    # Cross-check inclusion-exclusion against coefficients of ((1+t)^7-1)^m.
    answer = sum((-1)**(m-k)*comb(m,k)*comb(PLANES*k,n) for k in range(m+1))
    coefficients = [1]+[0]*n
    for _ in range(m):
        coefficients = [sum(comb(PLANES,j)*coefficients[t-j]
                            for j in range(1,min(PLANES,t)+1)) for t in range(n+1)]
    check(answer==coefficients[n])
    return answer


def count(n):
    counts = Counter()
    ranks = Counter()
    eligible_geometries = 0
    for m in range(1,min(n,len(OFFSETS))+1):
        weight = multiplicity(m,n)
        for support in combinations(OFFSETS,m):
            counts['all'] += weight
            if not CORNERS.issubset(support):
                counts['missing_corner'] += weight
                continue
            counts['covers_all'] += weight
            amp, phase = incidence(support)
            extra = ambiguity(support,amp)
            ra, rp = rank(amp), rank(phase)
            bound = ra + rp + 2
            check(ra<=51 and rp<=48 and bound<=101)
            ranks[bound] += weight
            if extra:
                check(ra<51)
                counts['covered_with_parity_obstruction'] += weight
            else:
                check(n==6 and m==6 and bound==101)
                eligible_geometries += 1
                counts['passes_necessary_tests'] += weight
    total = comb(PLANES*len(OFFSETS),n)
    possible = counts['passes_necessary_tests']
    check(counts['all']==total==counts['missing_corner']+counts['covers_all'])
    check(counts['covers_all']==counts['covered_with_parity_obstruction']+possible)
    check(sum(ranks.values())==counts['covers_all'])
    check(possible==ranks[101])
    check(eligible_geometries==(8 if n==6 else 0))
    if n==6:
        check(possible==PLANES**4*(14*14+14*7+14*7))
    return dict(exposures=n,total=total,missing_corner=counts['missing_corner'],
                all_corners=counts['covers_all'],
                parity_deficient_with_all_corners=counts['covered_with_parity_obstruction'],
                covered_rank_bounds={str(k):v for k,v in sorted(ranks.items())},
                surviving_offset_sets=eligible_geometries,
                candidates=possible, uniform_ceiling=str(Fraction(possible,total)))


if __name__=='__main__':
    print(json.dumps([count(n) for n in range(1,7)],indent=2))
