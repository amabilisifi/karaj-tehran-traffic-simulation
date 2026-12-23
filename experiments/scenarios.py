"""Scenario and one-factor sensitivity experiments; paired replication seeds."""
import argparse, json, time
from dataclasses import dataclass, asdict
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from copy import deepcopy
from statistics import mean
from src.arrivals import load_demand
from src.simulation import Simulation, Settings
from experiments.calibrate import stats, write_csv

@dataclass(frozen=True)
class Scenario:
    name: str
    ramp: str = ''
    factor: float = 1.
    trucks: float = .15
    cameras: bool = True
    speed: float = 100.
    warning: float = 600.
    headway: float = 1.5
    reaction: float = 1.
    sigma: float = .15

def design(sigma=.15):
    from dataclasses import replace
    b=Scenario('baseline',sigma=sigma)
    rows=[b]
    for ramp in load_demand()['entrances']:
        for f in (.8,1.2): rows.append(replace(b,name=f'{ramp}_{f}',ramp=ramp,factor=f))
    for key,values in [('trucks',(.05,.25)),('cameras',(False,)),('speed',(80,120)),('warning',(300,1000)),('headway',(1.,2.5)),('reaction',(.8,1.2)),('sigma',(0.,.3))]:
        for v in values:
            if v!=getattr(b,key): rows.append(replace(b,name=f'{key}_{v}',**{key:v}))
    rows.append(replace(b,name='combined',speed=90,warning=900,headway=2.))
    return rows

def demand_for(s):
    d=deepcopy(load_demand()); d['truck_probability']=s.trucks; d['reaction_scale']=s.reaction
    if s.ramp:
        for key in ('min_vph','max_vph'): d['entrances'][s.ramp][key]*=s.factor
    return d

def run_one(job):
    s,seed,hours,warmup,dt=job; start=time.perf_counter()
    sim=Simulation(Settings(hours*3600,warmup*60,dt,s.speed,s.warning,s.headway,trajectory_count=0),seed,demand=demand_for(s),noise_sigma=s.sigma,cameras_enabled=s.cameras)
    result=sim.run(); samples=[r for r in sim.samples if r['time_s']>=warmup*60]; q=[r['count'] for r in samples if r['kind']=='queue']; speeds=[r for r in samples if r['kind']=='segment' and r['count']]
    count=sum(r['count'] for r in speeds)
    return dict(**asdict(s),seed=seed,hours=hours,warmup_min=warmup,dt=dt,wall_s=time.perf_counter()-start,**result,max_sampled_ramp_queue=max(q,default=0),mean_sampled_speed_kmh=3.6*sum(r['count']*r['speed_mps'] for r in speeds)/count if count else None)

METRICS=('mean_delay_all_s','accidents_per_hour','max_sampled_ramp_queue','mean_sampled_speed_kmh','exited')
def summarize(rows):
    out=[]; baseline={r['seed']:r for r in rows if r['name']=='baseline'}
    for name in dict.fromkeys(r['name'] for r in rows):
        group=[r for r in rows if r['name']==name]; row=dict(name=name,n=len(group))
        for k in METRICS:
            vals=[r[k] for r in group if r[k] is not None]; diffs=[r[k]-baseline[r['seed']][k] for r in group if r['seed'] in baseline and r[k] is not None and baseline[r['seed']][k] is not None]
            for prefix,v in [(k,vals),(k+'_paired_delta',diffs)]:
                row.update({prefix+'_'+a:b for a,b in (stats(v) if v else dict(mean=None,sd=None,lo=None,hi=None)).items()})
        out.append(row)
    return out

def main():
    p=argparse.ArgumentParser(); p.add_argument('--reps',type=int,default=20); p.add_argument('--hours',type=float,default=12); p.add_argument('--warmup-min',type=float,default=30); p.add_argument('--dt',type=float,default=.5); p.add_argument('--seed',type=int,default=2000); p.add_argument('--workers',type=int,default=1); p.add_argument('--sigma',type=float,default=.15); p.add_argument('--smoke',action='store_true'); p.add_argument('--output',default='outputs/scenarios'); a=p.parse_args()
    if a.reps<2 or a.workers<1 or a.seed<0 or not 0<=a.sigma<=.5: p.error('invalid settings')
    Settings(a.hours*3600,a.warmup_min*60,a.dt)
    scenarios=design(a.sigma)
    if a.smoke: scenarios=[s for s in scenarios if s.name in ('baseline','cameras_False','combined')]
    out=Path(a.output); out.mkdir(parents=True,exist_ok=True)
    if (out/'runs.csv').exists(): p.error('output already contains runs; choose a fresh directory')
    (out/'settings.json').write_text(json.dumps(dict(arguments=vars(a),scenarios=[asdict(s) for s in scenarios]),indent=2)); rows=[]
    with ProcessPoolExecutor(max_workers=a.workers) as pool:
        for r in pool.map(run_one,[(s,a.seed+i,a.hours,a.warmup_min,a.dt) for s in scenarios for i in range(a.reps)]):
            rows.append(r); write_csv(out/'runs.csv',rows); print(r['name'],r['seed'],flush=True)
    summary=summarize(rows); write_csv(out/'summary.csv',summary)
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    for k in METRICS[:3]:
        fig,ax=plt.subplots(figsize=(10,max(3,len(summary)*.3))); valid=[r for r in summary if r[k+'_mean'] is not None]; ax.barh([r['name'] for r in valid],[r[k+'_mean'] for r in valid]); ax.set_xlabel(k); fig.tight_layout(); fig.savefig(out/(k+'.png')); plt.close(fig)
if __name__=='__main__': main()
