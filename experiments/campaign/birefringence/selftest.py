"""PW05 public validation. No campaign key, private file, network or provider required.

Run python3 -ISB selftest.py. A 24-complex-unknown interface solve replaces the
transfer algorithm. The census scans each integer gain, packs detector strings,
and checks for aliases by projection, without interval branching or preview.
"""
import cmath
import itertools
import math
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from birefringence import kernel

PUBLIC={'films': [[742, 12, 1.49, 1.82, 0.015, 0.041], [1261, 47, 1.83, 1.56, 0.037, 0.029], [899, 91, 1.52, 1.67, 0.011, 0.034], [1583, 133, 2.1, 1.81, 0.048, 0.023], [988, 173, 1.71, 2.04, 0.042, 0.052]], 'ports': [[0, 2], [4, 1], [2, 5], [3, 4], [1, 3], [5, 0]]}
ORDERS=tuple(itertools.permutations(range(5)))
PORTS=[(1,0),(0,1)]+[(1/math.sqrt(2),s/math.sqrt(2)) for s in (1,-1,1j,-1j)]


def solve(rows):
    # Each row is an augmented complex equation. Normalize the pivot row.
    n=len(rows)
    for k in range(n):
        i=max(range(k,n),key=lambda j:abs(rows[j][k]))
        rows[i],rows[k]=rows[k],rows[i]
        row=rows[k]
        norm=row[k]
        if abs(norm)<1e-10:raise ArithmeticError("Singular interface system.")
        for j in range(k,n+1):row[j]/=norm
        for other in rows[k+1:]:
            z=other[k]
            if z:
                for j in range(k,n+1):other[j]-=z*row[j]
    x=[0j]*n
    for i in reversed(range(n)):
        x[i]=rows[i][-1]-sum(rows[i][j]*x[j] for j in range(i+1,n))
    return x


def scattering(order,L,p,q):
    # Unknowns are two reflected amplitudes in air, four left-face amplitudes
    # in each film, and two forward amplitudes in the substrate.
    rows=[[0j]*25 for _ in range(24)]
    for k in (0,1):
        rows[k][k]=1
        rows[k+2][k]=-1
        rows[k][-1]=rows[k+2][-1]=-PORTS[p][k]
        rows[20+k][22+k]=-1
        rows[22+k][22+k]=-1.46
    for i,index in enumerate(order):
        d,angle,u,v,a,b=PUBLIC["films"][index]
        for axis,n in enumerate((u+a*(360000/L**2-1),v+b*(360000/L**2-1))):
            theta=(angle+90*axis)*math.pi/180
            for side,sign in enumerate((1,-1)):
                col=2+4*i+2*axis+side
                phase=cmath.exp(2j*math.pi*d*n*sign/L)
                for j,z in enumerate((math.cos(theta),math.sin(theta))):
                    rows[4*i+j][col]=-z
                    rows[4*i+j+2][col]=-sign*n*z
                    rows[4*i+j+4][col]=z*phase
                    rows[4*i+j+6][col]=sign*n*z*phase
    result=solve(rows)
    x,y=result[-2:]
    r=sum(abs(z)**2 for z in result[:2])
    a,b=PORTS[q]
    power=1.46*abs(a.conjugate()*x+b.conjugate()*y)**2
    stokes=[1.46*(abs(x)**2+abs(y)**2),1.46*(abs(x)**2-abs(y)**2),
            1.46*(abs(x+y)**2-abs(x-y)**2)/2,1.46*(abs(x-1j*y)**2-abs(x+1j*y)**2)/2]
    assert abs(1-r-stokes[0])<1.e-11
    return [power,r]+stokes


def band(order,w,p,q):
    lines=[scattering(order,w+shift,p,q) for shift in (-3,0,3)]
    av=[sum((a,b,b,c))/4 for a,b,c in zip(*lines)]
    candidate=kernel.simulate(order,w,p,q)
    pred=[candidate["power"],candidate["reflection"]]+candidate["stokes"]
    assert max(abs(x-y) for x,y in zip(av,pred))<1.e-11
    return av


def matrix():
    values=[]
    margin=.5
    for order in ORDERS:
        row=[]
        for i in range(18):
            z=band(order,437+21*i,*PUBLIC["ports"][i%6])[0]*10**8
            margin=min(margin,.5-abs(z-round(z)))
            row.append(round(z))
        for w,p in [(463,4),(674,3),(841,2)]:
            band(order,w,p,0)
        values.append(row)
    # Near a rounding boundary a small continuous discrepancy is insufficient.
    # Compare every integer used in the subsequent gain sweep.
    for i in range(18):
        assert tuple(row[i] for row in values)==tuple(kernel._wave_line(i)), i
    assert margin>1.e-5
    print(len(ORDERS)*18,"independently rounded detector values match.")
    print("Independent 24-amplitude scattering checked on",len(ORDERS)*21*3,"monochromatic settings.")
    print("Minimum computed distance to a power rounding boundary in digitizer units",margin)
    return values


def campaigns(values):
    worlds=[]
    for row in values:
        packed=set()
        bins=[set() for _ in row]
        for g in range(8000,12001):
            word=0
            for v,cell in zip(row,bins):
                code=(v*g)//62500000000
                cell.add(code)
                word=word*32+code
            packed.add(word)
        worlds.append((packed,bins))
    drift=sum(all(w & z for w,z in zip(first[1],second[1]))
              for first,second in itertools.combinations(worlds,2))

    def separated(panel):
        mask=sum(31<<(5*(17-i)) for i in panel)
        observed=set()
        for strings,_ in worlds:
            group={s & mask for s in strings}
            if not observed.isdisjoint(group):return False
            observed.update(group)
        return True
    valid=[p for p in itertools.combinations(range(18),5) if separated(p)]
    assert len(valid)==4 and drift==16
    assert valid and len(valid)<14 and drift>0 # 14 possible extensions per 4-panel
    print("Guaranteed five-channel panels",len(valid),"of",math.comb(18,5))
    print("No four-channel panel guarantees recovery. Ambiguous drifting pairs with all channels",drift)
    print("Shared channels in every guaranteed design",len(set.intersection(*(set(p) for p in valid))))
    return valid


def checks(valid):
    for panel in itertools.combinations(range(18),5):
        preview=kernel.preview([{"channel":j} for j in panel])
        assert (preview["peak_multiplicity"]==1)==(panel in valid)
        assert (preview["ambiguous_signatures"]==0)==(panel in valid)
    print("All 8,568 design diagnostics agree with the direct scan.")
    assert kernel.preview([])["peak_multiplicity"]==120

if __name__=="__main__":
    if not __debug__:raise RuntimeError("Assertions required.")
    checks(campaigns(matrix()))
