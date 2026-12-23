"""Reproducible calibration with paired seeds and durable per-run results."""
import argparse, csv, json, math, time
from pathlib import Path
from statistics import mean, stdev
from concurrent.futures import ProcessPoolExecutor
from scipy.stats import t
from src.simulation import Simulation, Settings

GRID=[0,.05,.1,.15,.2,.25,.3,.4,.5]

def stats(values):
    n=len(values); m=mean(values)
    if n<2: return dict(mean=m,sd=None,lo=None,hi=None)
    sd=stdev(values); d=float(t.ppf(.975,n-1))*sd/math.sqrt(n)
    return dict(mean=m,sd=sd,lo=m-d,hi=m+d)

def run_one(job):
    sigma,seed,hours,warmup,dt=job
    start=time.perf_counter(); sim=Simulation(Settings(hours*3600,warmup*60,dt,trajectory_count=0),seed,noise_sigma=sigma)
    r=sim.run(); return dict(sigma=sigma,seed=seed,hours=hours,warmup_min=warmup,dt=dt,seconds=time.perf_counter()-start,**r)

def summarize(rows):
    result=[]
    for sigma in sorted({r['sigma'] for r in rows}):
        group=[r for r in rows if r['sigma']==sigma]; a=stats([r['accidents_per_hour'] for r in group]); delays=[r['mean_delay_all_s'] for r in group if r['mean_delay_all_s'] is not None]; d=stats(delays) if delays else dict(mean=None,sd=None,lo=None,hi=None)
        result.append(dict(sigma=sigma,n=len(group),**{'rate_'+k:v for k,v in a.items()},**{'delay_'+k:v for k,v in d.items()},all_zero=all(r['accidents']==0 for r in group)))
    return result

def write_csv(path,rows):
    if not rows: return
    temp=path.with_suffix('.tmp')
    with temp.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    temp.replace(path)

def main():
    p=argparse.ArgumentParser(); p.add_argument('--sigmas',nargs='+',type=float,default=GRID); p.add_argument('--reps',type=int,default=10); p.add_argument('--hours',type=float,default=12); p.add_argument('--warmup-min',type=float,default=30); p.add_argument('--dt',type=float,default=.5); p.add_argument('--seed',type=int,default=1000); p.add_argument('--workers',type=int,default=1); p.add_argument('--output',default='outputs/calibration'); a=p.parse_args()
    if a.reps<2 or a.workers<1 or a.seed<0 or any(not math.isfinite(s) or s<0 for s in a.sigmas) or len(set(a.sigmas))!=len(a.sigmas): p.error('invalid replication, seed, worker or sigma settings')
    Settings(a.hours*3600,a.warmup_min*60,a.dt)
    out=Path(a.output); out.mkdir(parents=True,exist_ok=True)
    if (out/'runs.csv').exists(): p.error('output already contains runs; choose a fresh directory')
    (out/'settings.json').write_text(json.dumps(vars(a),indent=2)); jobs=[(s,a.seed+i,a.hours,a.warmup_min,a.dt) for s in a.sigmas for i in range(a.reps)]; rows=[]
    with ProcessPoolExecutor(max_workers=a.workers) as pool:
        for row in pool.map(run_one,jobs):
            rows.append(row); write_csv(out/'runs.csv',rows); print(f'{len(rows)}/{len(jobs)} sigma={row["sigma"]} seed={row["seed"]} accidents={row["accidents"]}',flush=True)
    summary=summarize(rows); write_csv(out/'summary.csv',summary)
    eligible=[r for r in summary if r['rate_hi'] is not None and r['rate_hi']<=2 and not r['all_zero']]
    full=a.hours==12 and a.warmup_min==30 and a.reps>=10
    candidate=max(eligible,key=lambda r:(r['rate_mean'],-r['sigma'])) if eligible and full else None
    (out/'decision.json').write_text(json.dumps(dict(full_protocol=full,statistical_candidate=candidate,selected_sigma=None,note='Candidate requires physical behavior review and independent confirmation. All-zero samples are inconclusive for this screening rule.'),indent=2))
if __name__=='__main__': main()
