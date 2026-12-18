"""A synthetic binary cluster. Infer amplitudes and predict forces at an unseen geometry."""
from __future__ import annotations
from copy import deepcopy
import math
from pathlib import Path
import sys

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from rockyscience import InstrumentRegistry


def fixture():
    # Demonstration parameters in eV and angstrom. This is not a material fit.
    model = dict(species=[0,1,1,0]*4, masses=[45,90,90,45]*4,
                 gupta={name:dict(A=a, p=9, xi=1.3, q=3, r0=2.5)
                        for name, a in zip(("00","01","10","11"), (.17,.13,.13,.11))},
                 delta=[dict(rc=2.35, w=.57),dict(rc=2.74, w=.5),dict(rc=2.61, w=.39)])
    sites = [x + .04*math.cos(2*i+j) for i in range(16)
             for j,x in enumerate((2.55*(i%2), 2.43*((i//2)%2), 2.5*(i//4)))]
    displaced = [v+.09*math.sin(k) for k,v in enumerate(sites)]
    return model, sites, displaced


def apply_fit(baseline, values):
    model = deepcopy(baseline)
    for pair, value in zip(model["delta"], values, strict=True):
        pair["c"] = value
    return model


def main():
    probe = InstrumentRegistry(include_user=False).probe
    baseline, training, held = fixture()
    teacher = apply_fit(baseline, [.06,-.045,.011])
    def forces(m, x):
        return probe("mlff", dict(op="gupta_eval", model=m, coords48=x))["forces48_eV_A"]
    sample = dict(coords48=training, forces48_eV_A=forces(teacher,training))
    report = probe("mlff", dict(op="gupta_force_fit", model=baseline, samples=[sample]))
    fitted = apply_fit(baseline,report["amplitudes_eV"])
    observed = forces(teacher,held)
    def rms(m):
        return math.sqrt(math.fsum((e-v)**2 for e,v in zip(observed,forces(m,held)))/48)
    print("Force RMSE at the second geometry, eV per angstrom")
    print("Before", rms(apply_fit(baseline,[0.]*3)))
    print("After ", rms(fitted))
    return report


if __name__ == "__main__":
    main()
