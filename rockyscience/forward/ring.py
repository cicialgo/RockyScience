"""Public forward calculation. No inverse step, observations or grading constants."""
import math

def simulate(theta, trial):
    if type(trial) is not int or trial not in (0,1,2,3) or len(theta)!=13:
        raise ValueError("Expected 13 model parameters and trial index 0 to 3.")
    if any(type(x) not in (float,int) or not math.isfinite(x) or abs(x)>4 for x in theta):
        raise ValueError("Non-finite or invalid parameter.")
    k=theta[0]
    force=5.2 if trial==3 else 4.8
    u=[1+3*((((trial+2)*j*j+(9*trial+5)*j+13*trial+1)%53)/52) for j in range(24)]
    def rhs(a):
        return [(a[(j+1)%24]-a[j-2])*a[j-1]-k*a[j]+force+theta[1+j//2] for j in range(24)]
    ans=[]
    for step in range(1,33):
        midpoint=[x+.0125*f for x,f in zip(u,rhs(u))]
        u=[x+.025*f for x,f in zip(u,rhs(midpoint))]
        if step%8==0:
            ans.extend(u[::3])
    return ans+[u[19]]
