"""Run a compact demo or evaluate a custom layout. No host installation is required."""
import argparse
import json

if __package__:
    from . import DiffractionLab
else:
    from pathlib import Path
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from diffractionlab import DiffractionLab


def report(d):
    print("Positions", " ".join(map(str,d["offsets"])), "   Local rank", str(d["local_rank"])+"/101")
    print("Missing corners", d["missing_corners"], "   Parity aliases", d["parity_aliases"])
    print("Compared perturbation ",d["comparison"])
    for key in ("selected","outside"):
        w = d[key]
        print(f'  {key:<9} position {w["offset"]}, pixel {w["pixel"]:2d}   '
              f'{w["first"]:.7f} vs {w["second"]:.7f}   max difference {w["max_difference"]:.7f}')
    print(d["finding"])


def main():
    parser = argparse.ArgumentParser(description="Compare six beam positions in blind diffraction.")
    parser.add_argument("offsets",type=int,nargs="*",help="Six different IDs on the 3x3 grid, from 0 to 8.")
    parser.add_argument("--json",action="store_true",help="Print machine-readable results.")
    args = parser.parse_args()
    lab = DiffractionLab()
    if args.offsets:
        if len(args.offsets)!=6:
            parser.error("Supply six offsets, or none for the demonstration.")
        try:
            data = lab.check({"offsets":args.offsets})
        except ValueError as exc:
            parser.error(str(exc))
        if not args.json:
            report(data)
            print("Design accepted." if data["pass"] else "Choose a different layout.")
    else:
        data = lab.probe({"op":"compare"})
        if not args.json:
            print("Beam positions on a 6x6 specimen\n  0 1 2\n  3 4 5\n  6 7 8\n")
            report(data["before"])
            print("\n"+data["change"]+"\n")
            report(data["after"])
            print("\nA local rank test cannot establish unique global reconstruction.")
    if args.json:
        print(json.dumps(data,indent=2,allow_nan=False))


if __name__ == "__main__":
    main()
