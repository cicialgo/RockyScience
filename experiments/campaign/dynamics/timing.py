"""Exact feedback timing census for PD05 over 48 public model hypotheses.
Running python3 -ISB timing.py --witness includes compact maximizing policies.
No access to specimens, model records, reference solvers or private grading.
"""
from itertools import permutations, combinations, product
from collections import Counter
from functools import lru_cache
from pathlib import Path
import json
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import kernel

def census(with_witness=False):
    masses=[m for h in (5,6) for m in permutations((1,2,3,h))]
    times=tuple(range(10,101,5))
    population=tuple(range(len(masses)))
    codes={}
    for t in times:
        for e in range(2):
            codes[t,e]=[kernel._col_read(m,t,e) for m in masses]

    def batches(prev,size,rem):
        # Leave one later time per remaining reading on every branch.
        for ts in combinations([t for t in times if prev<t<=100-5*rem],size):
            for ends in product(range(2),repeat=size):
                yield tuple(zip(ts,ends))

    def partition(I,panel):
        bins={}
        for i in I:
            obs=tuple(codes[q][i] for q in panel)
            bins.setdefault(obs,[]).append(i)
        return {o:tuple(ids) for o,ids in bins.items()}

    def options(I,prev,blocks,singletons=False):
        for panel in batches(prev,blocks[0],sum(blocks[1:])):
            groups=partition(I,panel)
            if len(blocks)==1:
                score=sum(len(g)==1 for g in groups.values()) if singletons else len(groups)
                yield score,panel,()
            else:
                children=tuple((o,best(J,panel[-1][0],blocks[1:],singletons)) for o,J in groups.items())
                yield sum(tree[0] for o,tree in children),panel,children

    @lru_cache(None)
    def best(I,prev,blocks,singletons):
        return max(options(I,prev,blocks,singletons),key=lambda v:v[0])

    def replay(tree,i):
        _,panel,groups=tree
        obs=tuple(codes[q][i] for q in panel)
        if not groups:return panel,obs
        later,digits=replay(dict(groups)[obs],i)
        return panel+later,obs+digits

    report={}
    for blocks in ((3,),(1,2),(2,1),(1,1,1)):
        rows=list(options(population,0,blocks))
        tree=max(rows,key=lambda v:v[0])
        records=Counter()
        for i in population:
            qs,obs=replay(tree,i)
            assert len(qs)==len(obs)==3 and qs[0][0]<qs[1][0]<qs[2][0]
            records[obs]+=1
        assert tree[0]==len(records)
        # Optimize singleton leaves independently. A record with k>1 compatible
        # mass orders counts once above but certifies none of those orders.
        certs=list(options(population,0,blocks,True))
        cert=max(certs,key=lambda v:v[0])
        sizes=Counter(replay(cert,i)[1] for i in population)
        assert cert[0]==sum(n==1 for n in sizes.values())
        assert cert[0]<=len(sizes)<=tree[0] and sum(sizes.values())==len(population)
        result=dict(records=len(records),initial_panels=len(rows),
                    optimal_initial_panels=sum(r[0]==tree[0] for r in rows),
                    max_unique_orders=cert[0],
                    unique_optimal_initial_panels=sum(r[0]==cert[0] for r in certs),
                    unique_witness_bin_sizes=dict(sorted(Counter(sizes.values()).items())))
        if with_witness:
            result["witness"]=tree
            result["unique_witness"]=cert
        report["+".join(map(str,blocks))]=result
    return report

if __name__=="__main__":
    if not __debug__:raise RuntimeError("Run without -O")
    print(json.dumps(census("--witness" in sys.argv[1:]),sort_keys=True))
