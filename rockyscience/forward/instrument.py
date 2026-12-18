"""Eight explicit public forward probes with independent arithmetic checks."""
from decimal import Decimal, localcontext
from hashlib import sha256
from pathlib import Path
import math

from rockyscience.protocol import InstrumentProbe, make_verdict

PINS = {
        "wave":"765a0b20fca570110f230d4d0101ff184293dc3cc54e019d7ea2c56641a5ea95",
        "thermal":"6b0a9361c650026d8a10267c3bc9abd047cfeab922e0a0d000dc69ca2be0b380",
        "spin":"ef09084274e548579b7f0b8066294a1af4e20ea014be28f00a5ddab7f513bdf9",
        "flow":"2be2cb8f4afe14184696214c21ce0af2337e8c34cb2c8dcc084ddcb64194e07d",
        "topology":"4915a2e23f72afaf3d8286e81ef0c32fcef6122d8c6c2ec12ea16948e921ccd7",
        "optical":"85bf702f4de84f2724000f9ad737919f6bc4b35ef140d1b872f7db0f34cb05f4",
        "rig": "1855f875ad8e249733fdabb957eacbad31b31b32b79ad2c1b0406398f55d61af",
        "ring": "085ffdb841ab1c875b5c05fd0782696f8914955eaed82b814f543d553504daa8"}


def integrity():
    for key, digest in PINS.items():
        f = Path(__file__).with_name(key + ".py")
        if f.is_symlink() or sha256(f.read_bytes()).hexdigest() != digest:
            raise RuntimeError("Unexpected simulator bytes.")


integrity()
from . import rig, ring, topology, optical, independent, laboratory


def valid(test, reason):
    if not test:
        raise ValueError(reason)


def scalar(x, lo, hi):
    valid(type(x) in (int, float) and lo <= x <= hi, "Out of range or invalid numeric input.")
    return float(x)


def vector(x, n, lo, hi):
    valid(type(x) is list and len(x) == n, f"Expected a vector with {n} components.")
    return [scalar(a, lo, hi) for a in x]


def resonators(q):
    valid(set(q)=={"op","order","loads","omega"}, "Use op, order, loads and omega.")
    order = q["order"]
    valid(type(order) is list and len(order)==6 and all(type(x) is int for x in order)
          and sorted(order)==list(range(6)), "Use each cartridge ID 0 through 5 once.")
    loads = vector(q["loads"], 6, 0, 1)
    w = scalar(q["omega"], 0.1, 3)
    amplitudes = rig.simulate(order, loads, w)
    x = amplitudes[0]
    # Substitute the complex amplitudes into all seven force-balance equations.
    mass = [.50,.58,.65,.72,.83,.92]
    damp = [.10,.11,.12,.13,.14,.15]
    spring = [.54,.88,1.44,.72,1.20,1.83]
    coupling = [(spring[j]+1j*w*damp[j])*(y-x) for j,y in zip(order,amplitudes[1:])]
    errors = [abs((1.25-1.5*w*w+.18j*w)*x - sum(coupling) - .4)]
    errors.extend(abs(c-w*w*(mass[j]+load)*y)
                  for j,load,c,y in zip(order, loads, coupling, amplitudes[1:]))
    return {"op":"rig","displacement_re_im":[[z.real,z.imag] for z in amplitudes],
            "force_balance_max":max(errors),"consistent":max(errors)<=1e-10}


def decimal_trajectory(theta, trial):
    with localcontext() as ctx:
        ctx.prec = 50
        k,*offsets = [Decimal(str(x)) for x in theta]
        force = Decimal("5.2" if trial==3 else "4.8")
        drive = [force+b for b in offsets for _ in (0,1)]
        state = [1+Decimal(3)*(((2+trial)*j*j + (5+9*trial)*j + 1+13*trial)%53)/52
                 for j in range(24)]
        def slopes(u):
            aligned = zip(u[1:]+u[:1], u[-2:]+u[:-2], u[-1:]+u[:-1], u, drive)
            return [s-k*x+(a-b)*c for a,b,c,x,s in aligned]
        out = []
        for _ in range(4):
            for _ in range(8):
                mid = [x+d/80 for x,d in zip(state,slopes(state))]
                state = [x+d/40 for x,d in zip(state,slopes(mid))]
            out.extend(state[::3])
        return [float(x) for x in out+[state[19]]]


def forecast(q):
    valid(set(q)=={"op","theta","trial"}, "Use op, theta and trial.")
    theta = vector(q["theta"],13,-.6,1.2)
    valid(.8<=theta[0] and max(theta[1:])<=.6, "Expected drag in [0.8,1.2] and biases in [-0.6,0.6].")
    t=q["trial"]
    valid(type(t) is int and 0<=t<4, "Expected trial 0, 1, 2 or 3.")
    out=ring.simulate(theta,t)
    ref=decimal_trajectory(theta,t)
    valid(len(out)==len(ref)==33 and all(map(math.isfinite,out)), "Incomplete trajectory.")
    error=max(abs(a-b) for a,b in zip(out,ref))
    return {"op":"ring","stations":[out[i:i+8] for i in range(0,32,8)],"u19":out[32],
            "decimal_max":error,"consistent":error<=2e-12}


def index(x, lo, hi):
    valid(type(x) is int and lo<=x<=hi, f"Expected an integer from {lo} to {hi}.")
    return x


def green(q):
    valid(set(q)=={"op","theta","defect","site","freq"}, "Use op, theta, defect, site and freq.")
    theta=vector(q["theta"],4,-.1,.1)
    defect,site,freq=index(q["defect"],0,11),index(q["site"],0,23),index(q["freq"],2,18)
    return independent.chain(theta,defect,site,freq,topology.simulate)


def optics(q):
    valid(set(q)=={"op","thickness","wavelength","angle","pol"},
          "Use op, thickness, wavelength, angle and pol.")
    thickness=vector(q["thickness"],24,0,1000)
    wavelength=scalar(q["wavelength"],350,850)
    angle=scalar(q["angle"],0,60)
    valid(q["pol"] in ("s","p"), "Choose s or p polarization.")
    return independent.stack(thickness,wavelength,angle,q["pol"],optical.simulate)


EXAMPLES = [{"op":"rig","order":[0,1,2,3,4,5],"loads":[0]*6,"omega":1},
            {"op":"ring","theta":[1]+[0]*12,"trial":3},
            {"op":"topology","theta":[0.03,-0.02,0.01,0.04],"defect":3,"site":8,"freq":7},
            {"op":"optical","thickness":[80,60]*12,"wavelength":575,"angle":30,"pol":"s"}] + laboratory.EXAMPLES


class Forward:
    domain="forward"

    def status(self,workspace):
        integrity()
        return InstrumentProbe(self.domain,True,tuple(r["op"] for r in EXAMPLES),"Forward simulation with independent checks.")

    def probe(self,request,history=()):
        valid(type(request) is dict, "Use a JSON object.")
        integrity()
        if request=={"op":"guide"}:
            from copy import deepcopy
            return {"examples":deepcopy(EXAMPLES)}
        if request.get("op")=="rig":
            return resonators(request)
        if request.get("op")=="ring":
            return forecast(request)
        if request.get("op")=="topology":
            return green(request)
        if request.get("op")=="optical":
            return optics(request)
        op=request.get("op")
        if type(op) is str and op in laboratory.OPERATIONS:
            return laboratory.OPERATIONS[op](request)
        raise ValueError("Use guide to list available forward experiments.")

    def verify(self,submission,spec,*,mode="public"):
        return make_verdict(domain=self.domain,mode=mode,public_pass=False,
                            evidence_tier="unavailable",summary="Only forward checks are available.")
