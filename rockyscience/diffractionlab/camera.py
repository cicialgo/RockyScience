"""Public, unkeyed coherent camera at one focal plane. All values dimensionless."""
from cmath import exp
from itertools import product
from math import cos, pi, sin

PATCH = tuple(product(range(4), repeat=2))
GRID = tuple(product(range(6), repeat=2))
VISIBLE = tuple(k for k in range(36) if k not in (0, 1, 5, 6, 30))
FOURIER = tuple(tuple(exp(-2j*pi*(a*r+b*s)/6)/6 for a,b in PATCH) for r,s in GRID)
H, V = .04, .05
PATTERNS = {"row stripes": (1,0), "column stripes": (0,1), "checkerboard": (1,1)}
CORNERS = {0:0, 2:5, 6:30, 8:35}


def specimen():
    """Analytic specimen, illumination and known aberrations for this demonstration."""
    obj = [exp(.08*cos(1.8*r+2.1*s) + .53j*sin(.4+2.3*r-.8*s+.37*r*s)) for r,s in GRID]
    pupil = []
    for a,b in PATCH:
        u,w = a-1.5,b-1.5
        amp = .05*sin(1.3*a+.8*b) - .08*(u*u+w*w)
        phase = .19*cos(1.1*a-2.2*b)+.22*u*u*w-.14*u*w*w
        pupil.append(exp(amp+1j*phase))
    return obj, pupil


def alternative(name, anchor=0):
    """Explicit second specimen and illumination for a missing corner or a stripe ambiguity."""
    obj,pupil = specimen()
    if name in CORNERS:
        obj[CORNERS[name]] *= exp(.06)
        return obj,pupil
    a,b = PATTERNS[name]
    def sign(r,s):
        return (-1)**(a*r+b*s)
    orientation = sign(*divmod(anchor,3))
    obj = [z*exp(.06*sign(*site)) for z,site in zip(obj,GRID)]
    pupil = [z*exp(-.06*orientation*sign(*site)) for z,site in zip(pupil,PATCH)]
    return obj,pupil


def frame(sample,offset,deriv=False):
    """Return 31 masked pixel values. Optional real derivative rows include both blur axes."""
    obj,pupil = sample
    x,y = divmod(offset,3)
    indices = [6*(x+a)+y+b for a,b in PATCH]
    wave = [obj[j]*q for j,q in zip(indices,pupil)]
    raw, gradients = [], []
    for row in FOURIER:
        terms = [c*w for c,w in zip(row,wave)]
        field = sum(terms)
        raw.append(abs(field)**2)
        if deriv:
            g = [0.]*106
            for j,(index,u) in enumerate(zip(indices,terms)):
                val = 2*field.conjugate()*u
                g[index] = g[36+j] = val.real
                g[52+index] = g[88+j] = -val.imag
            gradients.append(g)
    out, jac = [], []
    for i in VISIBLE:
        r,s = GRID[i]
        k,l = 6*r+(s-1)%6,6*r+(s+1)%6
        p,q = (i-6)%36,(i+6)%36
        dh = raw[k]+raw[l]-2*raw[i]
        dv = raw[p]+raw[q]-2*raw[i]
        out.append(raw[i]+H*dh+V*dv)
        if deriv:
            line = [u + H*(a+b-2*u) + V*(c+d-2*u)
                    for u,a,b,c,d in zip(gradients[i],gradients[k],gradients[l],gradients[p],gradients[q])]
            line[104],line[105] = dh,dv
            jac.append(line)
    return out,jac


def rank(rows, tol=1.e-9):
    """Numerical rank by column-by-column elimination with partial row pivoting."""
    a = [r[:] for r in rows]
    h = 0
    for j in range(106):
        if h == len(a):
            break
        p = max(range(h,len(a)),key=lambda k:abs(a[k][j]))
        if abs(a[p][j]) <= tol:
            continue
        a[h],a[p] = a[p],a[h]
        pivot = a[h]
        for t in range(h+1,len(a)):
            line = a[t]
            if line[j]:
                ratio = line[j]/pivot[j]
                for k in range(j+1,106):
                    line[k] -= ratio*pivot[k]
        h += 1
    return h


def contrast(first,second):
    """Keep the strongest differing pixel and round away machine precision noise."""
    j = max(range(len(first)), key=lambda k:abs(first[k]-second[k]))
    gap = abs(first[j]-second[j])
    if gap<1.e-12:
        j = 0
    return dict(pixel=VISIBLE[j], first=round(first[j],10), second=round(second[j],10),
                max_difference=round(gap,10))
