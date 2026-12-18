"""Stateless public complex displacement calculation in dimensionless units."""
import math

def simulate(order, loads, omega):
    if len(order)!=6 or sorted(order)!=list(range(6)) or len(loads)!=6:
        raise ValueError("Six cartridge IDs and six added masses required.")
    if any(type(k) is not int for k in order) or not 0.1<=omega<=3 or not all(0<=x<=1 for x in loads):
        raise ValueError("Invalid ID, frequency or added mass.")
    catalog=((.50,.10,.54),(.58,.11,.88),(.65,.12,1.44),
             (.72,.13,.72),(.83,.14,1.20),(.92,.15,1.83))
    h=[]
    z=[]
    for i,load in zip(order,loads):
        m,c,k=catalog[i]
        spring=complex(k,omega*c)
        dyn=(m+load)*omega*omega
        rel=spring/(spring-dyn)
        h.append(rel)
        z.append(dyn*rel)
    base=0.4/(complex(1.25-1.5*omega*omega,.18*omega)-
              complex(math.fsum(zi.real for zi in z),math.fsum(zi.imag for zi in z)))
    return [base]+[base*a for a in h]
