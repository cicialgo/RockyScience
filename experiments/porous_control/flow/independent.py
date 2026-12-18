"""High-precision independent check of the public forward and sensitivity operators."""
from decimal import Decimal as D,localcontext
from kernel import simulate


def decimal_steady(a,p,y):
    """Scalar Gauss-Seidel iteration on the monotone equations with periodic wrap."""
    r=D(2).sqrt()/2
    s=D(3).sqrt()/2
    cosines=(D(1),r,D(0),-r,-D(1),-r,D(0),r)
    half=D(".5")
    sines=(D(0),half,s,D(1),s,half,D(0),-half,-s,-D(1),-s,-half)
    diag=[D(".9")+t*(1+D(".15")*y*cosines[i%8]) for i,t in enumerate(a)]
    c=[D(".36")+D(".12")*sines[i%12] for i in range(24)]
    u=[D(0)]*24
    for _ in range(160):
        z=u[:]
        for j in range(24):
            q=p[j]+D(".45")*(u[j-1]+u[(j+1)%24])
            u[j]=2*q/(diag[j]+(diag[j]**2+4*c[j]*abs(q)).sqrt())
        if max(abs(v-w) for v,w in zip(u,z))<D("1e-33"):
            return u
    raise ArithmeticError("Independent iteration unresolved.")


def validate_derivatives():
    with localcontext() as c:
        c.prec=50
        a=[D(90+(7*i)%41)/100 for i in range(24)]
        p=[D((23*i+7)%37-16)/5 for i in range(24)]
        y=D(".71")
        result=simulate(list(map(float,a)),list(map(float,p)),float(y),True)
        independent=decimal_steady(a,p,y)
        h=D("1e-10")
        report={"state_max":max(abs(x-float(v)) for x,v in zip(result["u"],independent))}
        for name,values in (("da",a),("dp",p)):
            errs=[]
            for j in range(24):
                saved=values[j]
                values[j]=saved+h
                hi=decimal_steady(a,p,y)
                values[j]=saved-h
                lo=decimal_steady(a,p,y)
                values[j]=saved
                for i in range(24):
                    errs.append(abs(float((hi[i]-lo[i])/(2*h))-result[name][i][j]))
            report[name+"_max"]=max(errs)
            report[name+"_count"]=len(errs)
        return report
