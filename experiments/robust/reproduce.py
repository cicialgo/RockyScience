"""Offline reproduction of uncertainty models, proof checks, and paired tallies."""
from argparse import ArgumentParser
from pathlib import Path
import json
import math
import subprocess
import sys

HERE = Path(__file__).resolve().parent

def run(folder,script,*args):
    return subprocess.run([sys.executable, "-ISB", script, *args], cwd=HERE/folder,
                          timeout=300, check=True, text=True, stdin=subprocess.DEVNULL,
                          stdout=subprocess.PIPE).stdout

def compare(a,b):
    if type(a) is not type(b):
        return False
    if isinstance(a,dict):
        return a.keys()==b.keys() and all(compare(v,b[k]) for k,v in a.items())
    if isinstance(a,list):
        return len(a)==len(b) and all(compare(x,y) for x,y in zip(a,b))
    if isinstance(a,float):
        return math.isclose(a,b,rel_tol=1e-12,abs_tol=1e-13)
    return a==b

def main():
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("--lean",type=Path)
    lean=parser.parse_args().lean
    for study,command in (("spectrum","reproduce.py"),("crosscheck","check.py"),
                          ("clock","risk.py"),("photometry","reproduce.py"),("tracer","reversal.py")):
        obj=json.loads(run(study,command))
        ref=json.loads((HERE/study/"results.json").read_text())
        if not compare(obj,ref):
            raise ValueError("Study result changed in "+study)
        print(study+" verified")
    table=run("aperture","verify.py")
    if table!=(HERE/"aperture"/"verified.txt").read_text():
        raise ValueError("Aperture table changed.")
    print(table.strip())
    if lean:
        if not lean.is_absolute() or not lean.is_file():
            parser.error("Specify the absolute path to the Lean 4.32.0 executable.")
        print(run("lean","check.py",str(lean)).strip())
    else:
        print("Lean certificate skipped. Use --lean with the path to a local binary.")

if __name__=="__main__":
    main()
