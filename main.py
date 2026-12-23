"""Run the reference engine and export reproducible CSV/JSON outputs."""
import argparse,csv,json
from pathlib import Path
from src.simulation import Simulation,Settings

def main():
    p=argparse.ArgumentParser(); p.add_argument('--hours',type=float,default=12); p.add_argument('--warmup-min',type=float,default=30); p.add_argument('--dt',type=float,default=.5); p.add_argument('--seed',type=int,default=42); p.add_argument('--speed',type=float,default=100); p.add_argument('--warning',type=float,default=600); p.add_argument('--headway',type=float,default=1.5); p.add_argument('--output',default='outputs/run'); p.add_argument("--sample-s",type=float,default=30); p.add_argument("--queue-sample-s",type=float,default=5); p.add_argument("--trajectory-sample-s",type=float,default=1); p.add_argument("--trajectory-count",type=int,default=20); a=p.parse_args()
    s=Settings(a.hours*3600,a.warmup_min*60,a.dt,a.speed,a.warning,a.headway,a.sample_s,a.queue_sample_s,a.trajectory_sample_s,a.trajectory_count); sim=Simulation(s,a.seed); result=sim.run(); out=Path(a.output); out.mkdir(parents=True,exist_ok=True)
    result['seed']=a.seed; (out/'summary.json').write_text(json.dumps(result,indent=2)); print(json.dumps(result,indent=2))
    for name,rows in [('trips',[v.row(s.horizon) for v in sim.trips.values()]),('samples',sim.samples),('trajectory',sim.trajectory),('incidents',[dict(id=r.id,start=r.start,clear=r.clear,vehicles=sorted(r.vehicles),closures=r.closures) for r in sim.incidents.records])]:
        with (out/(name+'.csv')).open('w',newline='') as f:
            if rows: w=csv.DictWriter(f,fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
if __name__=='__main__': main()
