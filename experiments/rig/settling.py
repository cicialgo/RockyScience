"""Post-study diagnostic for the teaching rig's drive. Single worker, no model calls."""
import sys
from pathlib import Path
import csv
root=Path(__file__).resolve().parents[2]
sys.path.insert(0, str(root))
from rockyscience.rig_lab import ORDERS,CARTRIDGES,nonlinear,DRIVE
from rockyscience.packs.physics_sim.instrument import PhysicsInstrumentAdapter

p=PhysicsInstrumentAdapter()
writer=csv.writer(sys.stdout)
writer.writerow(('index','previous_gap','long_gap','refinement_delta','long_power','power_change'))
for i, order in enumerate(ORDERS):
    m,c,k=zip(*(CARTRIDGES[j] for j in order))
    res=p.probe(dict(op="duffing_rk4", masses=list(m), dampings=list(c), stiffnesses=list(k),
                     loads=[.20,0.,.15,.35,.08,.26], gamma=.35,omega=1.11,F0=DRIVE,link_a=-1,link_b=-1))
    old=abs(-.5*DRIVE*1.11*res['response_im']-res['average_power'])
    live=nonlinear(order)
    writer.writerow((i,old,live['balance_error'],live['step_error'],live['dissipation'],
                     abs(res['average_power']-live['dissipation'])))
