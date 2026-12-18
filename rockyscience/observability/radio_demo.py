"""Two synthetic polarized skies observed by the public five-station array.

Examples
--------
>>> demo([-2, 2])["resolving_bands"]
[]
>>> demo([-2, 0, 2])["resolving_bands"]
[0]

The second sky changes the first source's polarization phase by pi and its
rotation rate by pi/4. The phase change pi + n*pi/2 disappears at both
outer bands. This is a noiseless comparison of a specific pair of skies.
"""
from cmath import rect
from math import cos, exp, pi, sin, sqrt

_STATIONS = (0j, 1.3-.25j, .42+1.1j, -1.2+.54j, -.45-1.55j)
_DIRECTIONS = ((-.22, .15), (.07, .23), (.24, -.04), (-.14, -.21))
_TURNS = {-2: 2, -1: 1, 0: 0, 1: 3, 2: 4}
_TOL = 1e-12


def _gain(feed, f):
    station = feed // 2
    phase = .1*cos(1.35*(feed-1)) if feed else 0.
    delay = .3*sin(station-1+.8) if station else 0.
    amplitude = exp(.05*cos(feed+.2)) * f**(.18*sin(2*feed+.6))
    return rect(amplitude, phase + delay*(f-1))


def _cross_hands(band, shifted):
    """Ten complex visibilities in baseline order, RL then LR for each."""
    f = sqrt(12/(12+band))
    rotation = rect(1., pi*_TURNS[band]/8)
    gains = [_gain(k, f) for k in range(10)]
    result = []
    for a in range(5):
        b = (a+1) % 5
        baseline = (_STATIONS[a]-_STATIONS[b])*rotation
        rl = lr = 0j
        for j, (u, v) in enumerate(_DIRECTIONS):
            direction = complex(u+.002*cos(j), v-.005*sin(2*j))
            delay = (baseline*direction.conjugate()).real
            flux = rect(exp(-.23+.08*j)*f**(-.85+.29*j), -2*pi*f*delay)
            phase, rate = -.4+.5*j, -.8+.36*j
            if shifted and j == 0:
                phase += pi
                rate += pi/4
            polarization = rect(.18+.019*j, phase + 2*band*rate)
            rl += flux*polarization
            lr += flux*polarization.conjugate()
        result.append(gains[2*a]*gains[2*b+1].conjugate()*rl)
        result.append(gains[2*a+1]*gains[2*b].conjugate()*lr)
    return result


def demo(bands):
    """Compare two skies at two or three distinct integer bands, e.g. [-2, 0, 2].

    Each reading gives max |visibility A - visibility B| over five directed
    baselines and both crossed hands. Gaps at or below 1e-12 display as zero.
    Resolving this pair does not imply unique recovery of the sky.
    """
    if (type(bands) is not list or len(bands) not in (2, 3)
            or not all(type(n) is int and -2 <= n <= 2 for n in bands)
            or len(set(bands)) != len(bands)):
        raise ValueError("Choose two or three distinct integer bands from -2 to 2.")
    readings, resolving = [], []
    for n in bands:
        a, b = _cross_hands(n, False), _cross_hands(n, True)
        gap = max(abs(x-y) for x,y in zip(a,b))
        if gap > _TOL:
            resolving.append(n)
        readings.append({"band": n, "turn": _TURNS[n],
                         "max_complex_gap": round(gap, 12) if gap > _TOL else 0.0})
    return {"change": "First source gains pi in polarization phase and pi/4 in rotation rate.",
            "readings": readings, "resolving_bands": resolving,
            "finding": ("These bands distinguish the two example skies." if resolving else
                        "The two skies agree at every selected band. Try adding band 0.")}
