"""Rebuild the four physical studies using public inputs alone."""
from pathlib import Path
from argparse import ArgumentParser
import sys, json, subprocess

HERE=Path(__file__).resolve().parent
def run(p,*args):
    f=HERE/p
    return subprocess.run([sys.executable,"-ISB",str(f),*args],cwd=f.parent,
                          stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,
                          timeout=240,check=True,text=True).stdout

def need(ok,message):
    if not ok:raise ValueError(message)

def main():
    parser=ArgumentParser()
    parser.add_argument("--lean")
    parser.add_argument("--science-only",action="store_true")
    args=parser.parse_args()
    # The independent spin Hamiltonian, combinatorial lower bounds and witness policies.
    qs=run("manybody/census.py")
    need("0 of 53130 and 15 of 177100" in qs and "No adaptive four-scan policy" in qs,"Spin census")
    splits=run("manybody/timing.py")
    need(all(s in splits for s in ("2/25 feasible","40/300 feasible","46/2300 feasible",
                 "3/12650 feasible","91 witness policies verified")),"Spin splits")
    print("Spin spectroscopy verified. Fixed 6. One feedback 5. Every two-batch split works.")
    # Jones boundary conditions, discrete gain census and batch optimization.
    op=run("birefringence/selftest.py")
    need("4 of 8568" in op and "all channels 16" in op,"Optical census")
    data=run("birefringence/timing.py")
    need("2160 independently rounded detector values match." in data and
         "Distinct order and signature states 6138" in data, "Quantization")
    counts={"(1, 1, 1)":0,"(1, 1, 1, 1)":18,"(1, 1, 2)":18,"(1, 2, 1)":18,
            "(1, 3)":8,"(2, 1, 1)":122,"(2, 2)":85,"(3, 1)":84,"(4,)":0}
    need(all(f"{t} {n} viable" in data for t,n in counts.items()),"Optics timing")
    print("Thin films verified. Fixed 5. One feedback 4. Drifting gain leaves 16 ambiguous pairs.")
    # Chronological constraints apply to each branch.
    des=run("dynamics/direct.py")
    need("97 of 62016" in des,"Four exposures")
    values=json.loads(run("dynamics/timing.py"))
    for k,row in {"3":(40,11,7752),"1+2":(47,1,34),"2+1":(47,2,612),"1+1+1":(48,4,34)}.items():
        need(tuple(values[k][n] for n in ("records","optimal_initial_panels","initial_panels"))==row,k)
    for k,pair in {"3":(34,1),"1+2":(46,1),"2+1":(46,2),"1+1+1":(48,4)}.items():
        result=values[k]
        need((result["max_unique_orders"],result["unique_optimal_initial_panels"])==pair,k)
        sizes=result["unique_witness_bin_sizes"]
        need(sizes["1"]==pair[0] and sum(sizes.values())==result["records"] and
             sum(int(n)*freq for n,freq in sizes.items())==48,"witness")
    print("Collision design verified. The maxima are 40, 47 or 48 distinct records and 34, 46 or 48 uniquely identified orders.")
    z=json.loads(run("impedance/validate.py"))
    need(z["max_direct_discrepancy"]<5e-13 and z["max_derivative_error"]<1e-8
          and z["nominal_rank"]["real_rank_at_uniform"]==72 and
          0<=z["gap"]==z["dual_upper"]-min(z["smooth_sheet_power"])<1e-10 and
          0<=z["norm_error"]<1e-12,"Sheet")
    print("Admittance, dissipated power, derivatives and dual bound verified on the test sheet.")
    if args.lean:
        lean=Path(args.lean)
        need(lean.is_absolute() and lean.is_file(),"Specify a local absolute Lean path")
        print(run("theory/check.py",str(lean)).strip())
    else:print("Lean proof not checked. Add --lean and the absolute path to Lean 4.32.0.")
if __name__=="__main__":main()
