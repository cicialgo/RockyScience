"""Reproduce a one-sensor decision reversal without querying a specimen."""
from fractions import Fraction as F
from hashlib import sha256
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
HASH = 'cb56b0719c69241527e1b2028719a96f93fd27c09c320457998cf369cb9b714a'
if not __debug__ or sha256((HERE/'kernel.py').read_bytes()).hexdigest()!=HASH:
    raise RuntimeError('Use the original kernel with assertions enabled.')
sys.path.insert(0,str(HERE))
from kernel import simulate
from check_physics import check

PULSE = [F('.975')/12+F('.022')*(i==7)+F('.003')*(i==9) for i in range(12)]
READING = F('.04318866')
LIMIT = F('.03')
EPS = F('1e-10')


def baseline(row):
    return sum(u*v for u,v in zip(PULSE,row,strict=True))


def slope(row):
    return row[3]-row[7]


def study(sensor,costs,error):
    m, g = baseline(sensor),slope(sensor)
    assert g>0 and abs(m-READING)<error-EPS
    def interval(radius):
        left,right = ((READING-m+sign*radius)/g for sign in (-1,1))
        assert -LIMIT<left<0<right<LIMIT
        return left,right
    ends = interval(error)
    for delta in ends:
        x = PULSE.copy()
        x[3] += delta
        x[7] -= delta
        assert sum(x)==1 and min(x)>=0
        assert abs(sum(u*v for u,v in zip(x,sensor))-READING)==error
    nominal = [baseline(c) for c in costs]
    worst, lower, upper = [],[],[]
    for c in costs:
        def at(delta):
            return baseline(c)+slope(c)*delta
        # Direct attainment and the signed detector upper bound must agree.
        worst.append(max(map(at,ends)))
        w = slope(c)/g
        assert worst[-1]==baseline(c)+w*(READING-m)+abs(w)*error
        lower.append(max(map(at,interval(error-EPS)))-F('2.1')*EPS)
        upper.append(max(map(at,interval(error+EPS)))+F('2.1')*EPS)
    point = nominal.index(min(nominal))
    robust = worst.index(min(worst))
    assert all(nominal[point]+F('4.2')*EPS<nominal[j] for j in range(3) if j!=point)
    margin = min(lower[j] for j in range(3) if j!=robust)-upper[robust]
    assert margin>0
    return dict(error_radius=float(error),transfer_endpoints=rounded(ends),
                nominal_costs=rounded(nominal),worst_costs=rounded(worst),
                point_valve=point,robust_valve=robust,
                robust_margin_lower_bound=float((margin*10**9//1)/10**9))


def rounded(v):
    return [round(float(x),10) for x in v]


def main():
    def checked(t,a,b):
        values = simulate(float(t),float(a),float(b))
        check(values,t,a,b,EPS)
        return [list(map(F,row)) for row in values]
    sensor = [r[3] for r in checked('1','0','0')]
    operation = checked('3.8','1','.06')
    costs = [[sum(row[13:])-F('.9')*row[13+k] for row in operation] for k in range(3)]
    cases = [study(sensor,costs,F(e)) for e in ('.0015','.00025')]
    assert [(case['point_valve'],case['robust_valve']) for case in cases]==[(1,2),(1,1)]
    return dict(scope='Constructed single-sensor example',reading=float(READING),
                kernel_sha256=HASH,transition_entry_error_bound=float(EPS),
                transfer_sensitivity=rounded(map(slope,costs)),
                sensor_sensitivity=round(float(slope(sensor)),10),cases=cases)


if __name__=='__main__':
    print(json.dumps(main(),indent=2,sort_keys=True))
