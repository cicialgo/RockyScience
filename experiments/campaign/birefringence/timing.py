"""Offline counterfactual study of batching. No calibration key or recorded answers.

The commissioning task requires a globally separating fixed panel. Here we allow
subsequent channels to depend on earlier readings and require recovery of film
order under every stable integer gain. An adaptive policy may branch between
batches only. This diagnostic is separate from scoring and model-visible files.
"""
import itertools
import math
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from birefringence.selftest import matrix


def packed_worlds(values):
    # Collapse gains only if all eighteen channel codes are identical.
    for j,row in enumerate(values):
        signatures=set()
        for g in range(8000,12001):
            word=sum(((g*a)//62500000000)<<(5*i) for i,a in enumerate(row))
            signatures.add(word)
        for word in sorted(signatures):
            yield j,word


def decision(worlds,batches,available,want_all=False):
    # The order index is sorted and remains sorted after partitioning.
    if not batches or worlds[0][0]==worlds[-1][0]:return worlds[0][0]==worlds[-1][0]
    successes=0
    for channels in itertools.combinations(available,batches[0]):
        mask=sum(31<<(5*i) for i in channels)
        if len(batches)==1:
            owner={}
            for order,word in worlds:
                if owner.setdefault(word & mask,order)!=order:break
            else:
                successes+=1
                if not want_all:return True
            continue
        remaining=tuple(i for i in available if i not in channels)
        branches={}
        for world in worlds:
            branches.setdefault(world[1] & mask,[]).append(world)
        unresolved=[g for g in branches.values() if g[0][0]!=g[-1][0]]
        if all(decision(g,batches[1:],remaining) for g in sorted(unresolved,key=len,reverse=True)):
            successes+=1
            if not want_all:return True
    return successes if want_all else False


def schedules(n):
    if n==0:yield ()
    for first in range(1,n+1):
        for tail in schedules(n-first):
            yield (first,)+tail


if __name__=='__main__':
    if not __debug__:raise RuntimeError("Assertions required.")
    states=list(packed_worlds(matrix()))
    assert len(states)==6138 and len(set(states))==6138
    print("Distinct order and signature states",len(states),flush=True)
    counts={}
    for sizes in [(1,1,1)]+list(schedules(4)):
        passed=decision(states,sizes,tuple(range(18)),True)
        counts[sizes]=passed
        print(sizes,passed,"viable first batches out of",math.comb(18,sizes[0]),flush=True)
    assert counts[1,1,1]==0 and counts[1,1,1,1]>0 and counts[4,]==0
