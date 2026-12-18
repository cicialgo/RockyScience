"""Check how many globally safe six-setting panels remain after an initial choice."""
from collections import Counter
from functools import lru_cache
from itertools import combinations
from pathlib import Path
import argparse, json, math, sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import kernel

def check(t,msg):
    if not t:raise ValueError(msg)

@lru_cache(maxsize=1)
def pairs():
    # Each bit in a mask represents one of the 496 unordered model pairs.
    codes=[[kernel._pq_code(k,q,b) for k in range(32)] for q in range(5) for b in range(5)]
    return [sum((x==y)<<j for j,(x,y) in enumerate(combinations(row,2))) for row in codes]

def safe(panel):
    # Avoiding a common four-setting match is equivalent to distance >= 3.
    columns=pairs()
    return not any(columns[a]&columns[b]&columns[c]&columns[d] for a,b,c,d in combinations(panel,4))

def count(prefix):
    n=len(prefix)
    check(0<=n<=6 and len(set(prefix))==n and all(type(i) is int and 0<=i<25 for i in prefix),'invalid prefix')
    more=sorted(set(range(25))-set(prefix))
    return sum(safe((*prefix,*p)) for p in combinations(more,6-n))

def report():
    panels=list(filter(safe,combinations(range(25),6)))
    freq=Counter(i for p in panels for i in p)
    profile=Counter(freq[i] for i in range(25))
    check(sum(profile.values())==25 and len(panels)==15 and sum(freq.values())==90,'panel census')
    check(all(sum(1 for p in panels if set(p).issuperset((i,)))==freq[i] for i in range(25)),'counts')
    print('Number of first settings grouped by remaining safe panels',dict(sorted(profile.items())))
    return profile

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('settings',nargs='*',help='up to six distinct q,band pairs with both indices in 0..4')
    args=parser.parse_args()
    if not args.settings:
        profile=report()
        path=HERE/'prefix-counts.json'
        if path.is_file():
            published=json.loads(path.read_text())
            check({str(k):v for k,v in profile.items()}==published['profile'],'published profile')
            for model,rb in published['observed'].items():
                for a,degree in rb.items():
                    check(degree in profile and model in ('sol','flash','pro') and a in ('V','S'),'observed degree')
            print('Recorded first-choice counts by model',published['observed'])
        return
    try:
        prefix=[]
        for arg in args.settings:
            q,b=map(int,arg.split(','))
            check(0<=q<5 and 0<=b<5,'index out of range')
            prefix.append(5*q+b)
        left=count(prefix)
    except (TypeError,ValueError) as e:parser.error(str(e))
    print(left,'safe panels among',math.comb(25-len(prefix),6-len(prefix)),'possible completions')
if __name__=='__main__':main()
