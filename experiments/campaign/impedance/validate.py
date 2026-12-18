"""Offline controls. The independent complex solver assembles one cell at a time."""
import sys, math, cmath, json, hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from impedance import kernel as k, heating as r

def independent(g,c,w,d):
    ports=[(x,0) for x in (1,4,7,10)]+[(12,y) for y in (1,4,7,10)]
    ports.extend([(x,12) for x in (11,8,5,2)]+[(0,y) for y in (11,8,5,2)])
    # Assemble with a different node ordering, one RHS, then solve by dense elimination.
    pos=lambda x,y:x*13+y
    a=[[0j]*170 for _ in range(169)]
    for i in range(169):a[i][i]=complex(.009,.030*w)
    for i,(x,y) in enumerate(ports):a[pos(x,y)][169]=d[i]
    es=[]
    for x in range(12):
        for y in range(12):
            p=6*(y//2)+x//2
            i=pos(x,y)
            for m,n in ((i,i+13),(i+13,i+14),(i+14,i+1),(i+1,i)):
                eta=complex(g[p],w*c[p])/2
                a[m][n]-=eta
                a[n][m]-=eta
                a[m][m]+=eta
                a[n][n]+=eta
                es.append((p,m,n))
    for i in range(169):
        m=max(range(i,169),key=lambda j:abs(a[j][i]))
        a[m],a[i]=a[i],a[m]
        p=a[i]
        for j in range(i+1,169):
            if a[j][i]==0:continue
            z=a[j][i]/p[i]
            for n in range(i,170):a[j][n]-=z*p[n]
    u=[0j]*169
    for i in range(168,-1,-1):
        u[i]=(a[i][-1]-sum(z*x for z,x in zip(a[i][i+1:],u[i+1:])))/a[i][i]
    hp=[0.]*36
    for p,m,n in es:hp[p]+=g[p]*abs(u[m]-u[n])**2/2
    out=[u[pos(x,y)] for x,y in ports]
    assert abs(sum(z.real*amp for z,amp in zip(out,d))-.009*sum(abs(v)**2 for v in u)-sum(hp))<1e-11
    return out,hp

def run():
    # A fixed, smooth, reproducible specimen is independent of all evaluation keys.
    g=[1+.25*math.cos(i/3) for i in range(36)]
    c=[.35+.12*math.sin(i*.7) for i in range(36)]
    t0=[math.cos(j*.8)/4 for j in range(16)]
    diff=[]
    grads=[]
    for w in (.4,.85,1.5,2.05,2.8):
        a=k.simulate(g,c,w,heat=list(range(36)),derivative=True)
        out,p=independent(g,c,w,t0)
        prediction=[sum(v*d for v,d in zip(row,t0)) for row in zip(*a["response"])]
        diff.extend(abs(z-v) for z,v in zip(out,prediction))
        diff.extend(abs(r._ray(a["heat"][j],t0)-p[j]) for j in range(36))
        for j in (0,7,13,19,28,35):
            for field,factor in [(g,1.),(c,1j*w)]:
                v=field[j]
                eps=2e-5
                field[j]=v+eps
                hi=independent(g,c,w,t0)[0]
                field[j]=v-eps
                lo=independent(g,c,w,t0)[0]
                field[j]=v
                for m in range(16):
                    z=sum(t0[i]*a["gradient"][i][j][m] for i in range(16))
                    grads.append(abs(factor*z-(hi[m]-lo[m])/(2*eps)))
    assert max(diff)<5e-13 and max(grads)<1e-8
    modes=[]
    for patch,w,tau in [(7,.85,1.),(28,2.05,1.6)]:
        m=k.simulate(g,c,w,heat=[patch])["heat"][patch]
        modes.append([[tau*v for v in row] for row in m])
    x,pow,upper=r.optimum(*modes)
    assert abs(sum(v*v for v in x)-1)<1e-12
    assert 0<=upper-min(pow)<1e-10
    actual=[t*independent(g,c,w,x)[1][j] for j,w,t in [(7,.85,1.),(28,2.05,1.6)]]
    assert max(abs(a-b) for a,b in zip(pow,actual))<1e-12
    assert 0<=upper-min(actual)<1e-10
    solo=[r._largest(m)[0] for m in modes]
    compromise=[min(r._ray(m,d) for m in modes) for d in solo]
    dq=[dict(port=p,w=w) for p,w in ((0,.4),(5,2.8),(7,1.5),(10,.4),(12,1.5),(14,2.8))]
    assert k.preview(dq)["real_rank_at_uniform"]==72

    assert abs(upper-0.04778016192497)<1e-10 and max(compromise)<.00302
    print(json.dumps(dict(max_direct_discrepancy=max(diff),max_derivative_error=max(grads),
          nominal_rank=k.preview(dq),smooth_sheet_power=actual,dual_upper=upper,worst_if_single=compromise,
          norm_error=abs(sum(v*v for v in x)-1),gap=upper-min(actual))))
if __name__=="__main__":
    if not __debug__:raise RuntimeError("Assertions required.")
    run()
