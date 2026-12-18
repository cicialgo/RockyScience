"""Floating search only. The verifier is independent and uses rational arithmetic."""
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from explore import joint,single

def build():
    result={}
    for k in [9,6,8,10,11,12]:
        panel=sorted([1,2,3,4,5,7,k])
        n=11000 if k==9 else 900
        _,pt,q=joint(panel,n)
        low=[-q[1]]+q[2:9]
        high=[q[0]]+[x+s-t for x,s,t in zip(q[2:9],q[9:16],q[16:])]
        margin=4e-8 if k==9 else 0.00004
        high[0]+=margin
        low[0]-=margin
        if k==9:
            y={i:round(v,11) for i,v in zip(panel,pt)}
        row=[y.get(i,0) for i in panel]
        supports=[single(panel,row,s,n)[1] for s in [-1,1]]
        result[str(k)]=dict(low=[round(x,13) for x in low],high=[round(x,13) for x in high],
                             atoms=[sorted(a) for a in supports])
    return dict(common=[y.get(i,0) for i in range(1,13)],panels=result)
if __name__=='__main__':
    print(json.dumps(build(),indent=2,sort_keys=True))
