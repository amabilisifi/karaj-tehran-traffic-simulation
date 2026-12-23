"""Two-stage common-speed grid search with durable raw replication results."""
import argparse, csv, json, math
from itertools import product
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from experiments.scenarios import Scenario, run_one
from experiments.calibrate import stats, write_csv

LIMIT=2.0

def coarse_grid():
    return list(product(range(80,121,10),range(300,1001,100),[i/4 for i in range(4,11)]))

def fine_grid(centers):
    return sorted({(v+dv,w+dw,h+dh) for v,w,h in centers for dv,dw,dh in product((-5,0,5),(-50,0,50),(-.125,0,.125)) if 80<=v+dv<=120 and 300<=w+dw<=1000 and 1<=h+dh<=2.5})

def summarize(rows):
    groups={}
    for r in rows: groups.setdefault((r['speed'],r['warning'],r['headway']),[]).append(r)
    out=[]
    for (v,w,h),g in sorted(groups.items()):
        a=stats([r['accidents_per_hour'] for r in g]); ds=[r['mean_delay_all_s'] for r in g if r['mean_delay_all_s'] is not None]; d=stats(ds) if ds else dict(mean=None,sd=None,lo=None,hi=None)
        status='infeasible' if a['mean']>LIMIT else 'uncertain' if a['hi'] is None or a['hi']>LIMIT or all(r['accidents_per_hour']==0 for r in g) else 'supported'
        out.append(dict(speed=v,warning=w,headway=h,n=len(g),n_delay=len(ds),**{'rate_'+k:x for k,x in a.items()},**{'delay_'+k:x for k,x in d.items()},mean_feasible=a['mean']<=LIMIT,status=status))
    return out

def rank(rows):
    return sorted([r for r in rows if r['mean_feasible'] and r['delay_mean'] is not None and r['n']==r['n_delay']],key=lambda r:(r['delay_mean'],r['rate_mean'],r['speed'],r['warning'],r['headway']))

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--sigma',type=float,required=True); p.add_argument('--reps',type=int,default=20); p.add_argument('--hours',type=float,default=12); p.add_argument('--warmup-min',type=float,default=30); p.add_argument('--dt',type=float,default=.5); p.add_argument('--seed',type=int,default=3000); p.add_argument('--workers',type=int,default=1); p.add_argument('--top',type=int,default=3); p.add_argument('--smoke',action='store_true'); p.add_argument('--output',default='outputs/grid'); a=p.parse_args()
    if not all(map(math.isfinite,[a.sigma,a.hours,a.warmup_min,a.dt])) or not 0<=a.sigma<=.5 or a.reps<(2 if a.smoke else 20) or a.workers<1 or a.top<1 or a.seed<0 or a.dt<=0 or not 0<=a.warmup_min<a.hours*60: p.error('invalid settings')
    if not a.smoke and (a.hours!=12 or a.warmup_min!=30): p.error('full protocol requires 12 hours and 30 minute warmup; use --smoke for pilots')
    out=Path(a.output); out.mkdir(parents=True,exist_ok=True)
    if (out/'settings.json').exists(): p.error('choose a fresh output directory')
    (out/'settings.json').write_text(json.dumps(vars(a),indent=2)); rows=[]; seen=set()
    with (out/'runs.csv').open('x',newline='') as f, ProcessPoolExecutor(max_workers=a.workers) as pool:
        writer=None
        def stage(grid,label):
            nonlocal writer
            jobs=[]
            for v,w,h in grid:
                if (v,w,h) in seen: continue
                seen.add((v,w,h)); s=Scenario(f'{v}_{w}_{h}',speed=v,warning=w,headway=h,sigma=a.sigma)
                jobs.extend((s,a.seed+i,a.hours,a.warmup_min,a.dt) for i in range(a.reps))
            for r in pool.map(run_one,jobs):
                r=dict(stage=label,**r)
                if writer is None: writer=csv.DictWriter(f,fieldnames=list(r)); writer.writeheader()
                writer.writerow(r); f.flush(); rows.append(r); print(label,len(rows),r['name'],r['seed'],flush=True)
        stage([(100,600,1.5),(90,600,1.5)] if a.smoke else coarse_grid(),'coarse')
        first=summarize(rows); write_csv(out/'coarse_summary.csv',first)
        centers=[(r['speed'],r['warning'],r['headway']) for r in rank(first)[:a.top]]
        fine=fine_grid(centers)
        if a.smoke: fine=[x for x in fine if x not in seen][:1]
        stage(fine,'fine')
    summary=summarize(rows); write_csv(out/'summary.csv',summary); ranked=rank(summary); supported=[r for r in ranked if r['status']=='supported']
    (out/'decision.json').write_text(json.dumps(dict(smoke=a.smoke,best_mean_feasible=ranked[0] if ranked else None,best_supported=supported[0] if supported else None,final_policy=None,note='Pilot or screening only; independently confirm finalists and increase replications for uncertain rates. All-zero rates require additional rare-event assessment.'),indent=2))
if __name__=='__main__': main()
