"""Check this fixed research proof and two unprovable mutations with a local Lean 4.32.0."""
from pathlib import Path
import json,os,subprocess,sys,tempfile,hashlib
D=Path(__file__).resolve().parent
def validate(ok):
    if not ok:raise RuntimeError('Unexpected proof, compiler or diagnostic')
def check(bin):
    env=dict(PATH='/usr/bin:/bin',LANG='C.UTF-8')
    version=subprocess.check_output([str(bin),'--version'],text=True,timeout=10,env=env)
    validate('version 4.32.0,' in version)
    data=(D/'Midpoint.lean').read_bytes()
    validate(hashlib.sha256(data).hexdigest()==PROOF)
    src=data.decode()
    def compile_at(root,code):
        f=root/'Midpoint.lean'
        f.write_text(code)
        return subprocess.run([str(bin),'-j1',f.name],cwd=root,env=dict(env,HOME=str(root),TMPDIR=str(root)),
          text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=60)
    expected=["'Porous."+x+"' depends on axioms: [propext, Classical.choice, Quot.sound]" for x in
        ('positive_min','exclude_affine','require_curvature','quadratic_slice','pressure_mix')]
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        full=compile_at(root,src)
        validate(full.returncode==0 and full.stdout.splitlines()==expected)
        result={}
        for name,(before,after) in {
              'weaker_error_target':('¬ System ps m 59 0 32211328','¬ System ps m 60 0 32211520'),
              'excess_coefficient_bound':('1022679 * 1000000000000','1022680 * 1000000000000')}.items():
            validate(before in src)
            bad=compile_at(root,src.replace(before,after,1))
            line=bad.stdout.splitlines()[0]
            validate(bad.returncode!=0 and 'error:' in line and 'grind' in line)
            result[name]=line
    print(json.dumps(dict(version=version.strip(),source=PROOF,verified=expected,negative_controls=result),indent=2))
if __name__=='__main__':
    PROOF="d101a2a230914a85f9ac9cbbea955bfab65905d3ee39b6231f9b7114cceada9a"
    tool=Path(sys.argv[1]).expanduser().resolve(strict=True)
    validate(tool.is_file())
    check(tool)
