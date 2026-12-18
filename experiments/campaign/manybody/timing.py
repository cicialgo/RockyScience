"""Timing a single feedback decision for the public PQ05 instrument.

Run python3 -ISB timing.py alongside census.py and kernel.py. All 25 channels
are distinct. A prefix and each of its possible suffixes are unordered sets,
since there is no feedback within either block. The adversary can replace
one reading anywhere by any of the other 31 detector codes.

After a reply to the prefix, group models into A (no disagreement) and B
(exactly one disagreement). For the remaining block the necessary and
sufficient pairwise Hamming distances are 3 inside A, 2 across A and B, and
1 inside B. Indeed, each model permits a Hamming ball of radius 1 or 0 in
the remaining block. Two such balls are disjoint precisely when the distance
between centers exceeds the sum of the radii. A prefix succeeds if and only
if a disjoint suffix meeting all demands exists for EVERY possible reply.
Suffix choices for distinct replies are independent.

A bit in a large integer identifies a suffix. For each pair we accumulate
the bit sets of suffixes with at least 1, 2 or 3 differing coordinates.
Eliminate suffixes intersecting the prefix and intersect the surviving
sets for all pairs. For a second check, successful plans are replayed for
all 4,992 distinct model and corruption scenarios. For each failed prefix,
a single obstructing reply is checked separately by a search over channels
and outstanding pairwise demands. No sample, reference policy or private
parameter is read.

All four feedback times admit a five-scan policy. At the earliest time
only channels 8 and 23 work (q = 1 or 4 at band 3 in the index 5q + band).
The two-scan prefix has the highest feasible fraction. The counts describe
possible first sets, not the number of policies or model success rates.
The computation is exhaustive for the discrete codes. census.codes checks
the floating-point spectra independently and reports the bin margin.
"""
from itertools import combinations
from math import comb
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from census import codes, require

MODELS=tuple(range(32))
OUTPUTS=tuple(range(32))
CHANNELS=tuple(range(25))


def suffix_masks(G,d):
    suffixes=list(combinations(CHANNELS,d))
    containing=[0]*25
    for i,s in enumerate(suffixes):
        for q in s:containing[q]|=1<<i
    masks={}
    for x,y in combinations(MODELS,2):
        a=b=c=0
        for col,mask in zip(G,containing):
            if col[x]!=col[y]:
                c|=b&mask
                b|=a&mask
                a|=mask
        masks[x,y]=masks[y,x]=(0,a,b,c)
    return suffixes,containing,masks


def cells(G,prefix,d):
    """List possible replies, with an early witness when a clean pair is fatal."""
    replies={}
    for x in MODELS:
        ideal=tuple(G[q][x] for q in prefix)
        clean,dirty=replies.setdefault(ideal,([],[]))
        clean.append(x)
        if (d<3 and len(clean)>1) or (d<2 and dirty):
            return [(ideal,clean,dirty)]
        for j in range(len(prefix)):
            for v in OUTPUTS:
                if v==ideal[j]:continue
                y=ideal[:j]+(v,)+ideal[j+1:]
                a,b=replies.setdefault(y,([],[]))
                b.append(x)
                if d<2 and a:return [(y,a,b)]
    return sorted(((y,a,b) for y,(a,b) in replies.items() if len(a)+len(b)>1),
                  key=lambda z:-(len(z[1])*64+len(z[2])))


def possible(a,b,valid,masks):
    for x,y in combinations(a,2):
        valid&=masks[x,y][3]
        if not valid:return 0
    for x in a:
        for y in b:
            valid&=masks[x,y][2]
            if not valid:return 0
    for x,y in combinations(b,2):
        valid&=masks[x,y][1]
        if not valid:return 0
    return valid


def audit_obstruction(G,prefix,y,d,differences):
    """Rebuild the demands for the rejected reply without using suffix masks."""
    costs=[sum(G[q][x]!=v for q,v in zip(prefix,y)) for x in MODELS]
    viable=[x for x in MODELS if costs[x]<=1]
    available=sum(1<<q for q in CHANNELS if q not in prefix)
    needs=[(available&differences[x,y],3-costs[x]-costs[y])
           for x,y in combinations(viable,2)]

    def feasible(remaining,slots,demands):
        if not demands:return True
        if slots<=0:return False
        choice=None
        width=10**8
        for diff,required in demands:
            if required>slots:return False
            mask=diff&remaining
            n=bin(mask).count("1")
            if n<required:return False
            if n<width:choice,width=mask,n
        # Any solution must use at least one of the channels in choice.
        # Assign the solution to the branch of its first such channel.
        while choice:
            x=choice&-choice
            choice-=x
            remaining^=x
            next_needs=[(diff,r-int(bool(diff&x))) for diff,r in demands if r>1 or not (diff&x)]
            if feasible(remaining,slots-1,next_needs):return True
        return False

    require(len(viable)>1 and not feasible(available,d,needs),"failed prefix has no obstruction")


def audit_success(G,prefix,decision):
    """Replay clean and all one-substitution transcripts from original codes."""
    fallback=tuple(q for q in CHANNELS if q not in prefix)[:5-len(prefix)]
    transcripts=set()
    for x in MODELS:
        clean=tuple(G[q][x] for q in prefix)
        for j in range(5):
            for value in OUTPUTS:
                y=clean if j>=len(prefix) else clean[:j]+(value,)+clean[j+1:]
                suffix=decision.get(y,fallback)
                require(len(set(prefix+suffix))==5,"repeated channel")
                out=tuple(G[q][x] if k!=j else value for k,q in enumerate(suffix,len(prefix)))
                transcripts.add(y+out)
    require(len(transcripts)==32*(1+5*31),"response ambiguity")


def enumerate_prefixes(G,k):
    d=5-k
    suffixes,containing,masks=suffix_masks(G,d)
    differences={(x,y):sum(1<<q for q in CHANNELS if G[q][x]!=G[q][y])
                 for x,y in combinations(MODELS,2)}
    plans=[]
    failed=0
    for prefix in combinations(CHANNELS,k):
        usable=(1<<len(suffixes))-1
        for q in prefix:usable&=~containing[q]
        decision={}
        for y,a,b in cells(G,prefix,d):
            options=possible(a,b,usable,masks)
            if not options:
                audit_obstruction(G,prefix,y,d,differences)
                failed+=1
                break
            decision[y]=suffixes[(options&-options).bit_length()-1]
        else:
            audit_success(G,prefix,decision)
            plans.append(prefix)
    require(failed+len(plans)==comb(len(CHANNELS),k),"enumeration")
    return plans


def main():
    G=codes()
    # Reversal of chirality conjugates the twist and takes q to -q.
    inverse=lambda i:5*((-(i//5))%5)+i%5
    require(all(G[i][x]==G[inverse(i)][x^24] for i in CHANNELS for x in MODELS),
            "momentum mirror")
    for k,expected in enumerate((2,40,46,3),1):
        good=enumerate_prefixes(G,k)
        reflected={tuple(sorted(map(inverse,prefix))) for prefix in good}
        require(set(good)==reflected,"reflected prefix census")
        require(len(good)==expected,"unexpected prefix count")
        if k==1:require(good==[(8,),(23,)],"first channel")
        total=comb(25,k)
        print(f"{k}+{5-k}: {len(good)}/{total} feasible first sets "
              f"({100*len(good)/total:.4f}%), {total-len(good)} obstructions verified")
    print("91 witness policies verified against 4,992 transcripts each.")


if __name__=="__main__":main()
