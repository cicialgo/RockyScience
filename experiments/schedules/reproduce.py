"""Exact worst-case distinguishability under every arrangement of six scans.
No agent inputs, hidden instance, solver files, host library or API keys required.
"""
from itertools import combinations
from functools import lru_cache
from pathlib import Path
import json
import hashlib

root=Path(__file__).resolve().parent
src=(root.parent/'transfer/certificate.json').read_bytes()
table=json.loads(src)['codewords']
words=tuple(row['digits'] for row in table)
assert [tuple(r['bonds']) for r in table]==list(combinations(range(8),2))
assert all(len(x)==16 and set(x)<=set('012') for x in words)
dif={(i,j):sum((a!=b)<<k for k,(a,b) in enumerate(zip(words[i],words[j])))
     for i,j in combinations(range(len(words)),2)}
panels={n:list(combinations(range(16),n)) for n in range(1,7)}
masks={n:[sum(1<<x for x in c) for c in panels[n]] for n in panels}

@lru_cache(None)
def candidates(n,z,distance):
    # Integer bit vector of all n-subsets whose projection separates this pair.
    bits=bytearray((len(panels[n])+7)//8)
    for i,m in enumerate(masks[n]):
        if (z&m).bit_count()>=distance:
            bits[i//8]|=1<<(i%8)
    return int.from_bytes(bits,'little')

@lru_cache(None)
def final(n,state):
    good=(1<<len(panels[n]))-1
    for (i,a),(j,b) in combinations(state,2):
        if 1+a+b>n:return 0
        good &= candidates(n,dif[i,j],1+a+b)
        if not good:break
    return good

@lru_cache(None)
def possible(n,free):
    x=(1<<len(panels[n]))-1
    for d in range(16):
        if not free>>d&1:x &= ~candidates(n,1<<d,1)
    return x

def next_states(state,panel):
    groups={}
    for i,left in state:
        code=''.join(words[i][d] for d in panel)
        groups.setdefault(code,[]).append((i,left))
        if left:
            for j,b in enumerate(code):
                for c in ('012'):
                    if b!=c:
                        alt=code[:j]+c+code[j+1:]
                        groups.setdefault(alt,[]).append((i,0))
    return groups

def weight(state,r):return sum(1+2*r*left for _,left in state)

@lru_cache(40000)
def choose(blocks,state,free):
    if len(state)<=1:return ()
    if not blocks:return None
    k=blocks[0]
    if weight(state,sum(blocks))>3**sum(blocks):return None
    if len(blocks)==1:
        ok=final(k,state)&possible(k,free)
        return panels[k][(ok&-ok).bit_length()-1] if ok else None
    for qs in combinations([x for x in range(16) if free>>x&1],k):
        remain=free-sum(1<<d for d in qs)
        nxt=next_states(state,qs)
        groups=sorted((tuple(x) for x in nxt.values() if len(x)>1),
                      key=lambda g:weight(g,sum(blocks)-k),reverse=True)
        if all(choose(blocks[1:],g,remain) is not None for g in groups):
            return qs
    return None

def construct(blocks,state,free):
    scans=choose(blocks,state,free)
    if scans is None:raise AssertionError
    if not scans:
        i,=state
        return i[0]
    remain=free-sum(1<<d for d in scans)
    return {'d':scans,'out':{d:construct(blocks[1:],tuple(v),remain)
            for d,v in next_states(state,scans).items()}}

def verify(tree,schedule):
    costs={}
    for i,w in enumerate(words):
        for fault in [-1]+list(range(32)):
            z=tree
            used=[]
            j=0
            while type(z)!=int:
                scans=z['d']
                assert len(scans)==schedule[j]
                j+=1
                used.extend(scans)
                key=''.join(str((int(w[d])+(1+fault%2 if d==fault//2 else 0))%3) for d in scans)
                z=z['out'][key]
            assert z==i and len(used)==len(set(used))<=6
            costs[len(used)]=costs.get(len(used),0)+1
    return costs

def main():
    state=tuple((i,1) for i in range(len(words)))
    assert weight(state,5)>3**5
    rows=[]
    for k in range(6):
        for cuts in combinations(range(1,6),k):
            blocks=tuple(y-x for x,y in zip((0,)+cuts,cuts+(6,)))
            key='+'.join(map(str,blocks))
            sol=choose(blocks,state,65535)
            record=dict(blocks=key,feasible=sol is not None)
            if sol is not None:
                tree=construct(blocks,state,65535)
                record['first']=sol
                record['costs']=verify(tree,blocks)
                code=json.dumps(tree,separators=(',',':'),sort_keys=True)
                record['sha256']=hashlib.sha256(code.encode()).hexdigest()
            print(key,sol,flush=True)
            rows.append(record)
    assert len(rows)==32 and rows[-1]['feasible']
    out=dict(input_sha=hashlib.sha256(src).hexdigest(),bound_at_five=[weight(state,5),3**5],rows=rows)
    return json.dumps(out,sort_keys=True,indent=2)+'\n'

if __name__=='__main__':
    import sys
    s=main()
    dest=root/'schedules.json'
    if sys.argv[1:]==['--write']:
        with dest.open('x') as f:f.write(s)
    elif sys.argv[1:] or s!=dest.read_text():raise RuntimeError('schedule mismatch')
    print('All schedules and witnesses checked.')
