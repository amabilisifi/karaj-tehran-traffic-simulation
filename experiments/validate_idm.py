"""Deterministic delayed braking demonstration."""
from types import SimpleNamespace
from pathlib import Path
import csv
import matplotlib.pyplot as plt
from src.idm import State,History,advance,delayed_acceleration

def main():
    out=Path('outputs/idm'); out.mkdir(parents=True,exist_ok=True)
    rows=[]
    for tau in (0.,.5,1.,1.5):
        d=SimpleNamespace(reaction_s=tau,desired_speed_mps=30,acceleration_mps2=2,braking_mps2=3,headway_s=1.5,standstill_gap_m=2)
        e=History(0,State(0,20)); l=History(0,State(50,20))
        for k in range(40):
            t=k*.5; p=e.at(t); q=l.at(t); gap=q.x-p.x-4.5
            a=delayed_acceleration(t,d,e,l,4.5)
            rows.append((tau,t,p.v,q.v,gap,a))
            if gap<=0: break
            e.append(t+.5,advance(p,a)); l.append(t+.5,advance(q,-6 if 2<=t<5 else 0))
    with (out/'braking.csv').open('w') as f:
        w=csv.writer(f); w.writerow(['reaction_s','time_s','ego_mps','leader_mps','gap_m','acceleration_mps2']); w.writerows(rows)
    for tau in (0.,.5,1.,1.5):
        r=[x for x in rows if x[0]==tau]; plt.plot([x[1] for x in r],[x[4] for x in r],label=f'tau={tau}s')
    plt.axhline(0,color='black',linestyle='--'); plt.xlabel('Time (s)'); plt.ylabel('Net gap (m)'); plt.legend(); plt.tight_layout(); plt.savefig(out/'braking.png',dpi=160); plt.close()
if __name__=='__main__': main()
