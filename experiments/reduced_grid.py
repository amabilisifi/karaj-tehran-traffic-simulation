"""Short-horizon screening, with atomic checkpoints and resumable replications."""
import argparse, csv, json, math, time
from itertools import product
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor, as_completed
from experiments.scenarios import Scenario, run_one
from experiments.grid_search import summarize, rank
from experiments.calibrate import write_csv


def design(smoke=False):
    return [(80,600,1.75),(100,600,1.75)] if smoke else list(product((80,100,120),(300,600,1000),(1,1.75,2.5)))


def key(r):
    return (float(r['speed']),float(r['warning']),float(r['headway']),int(r['seed']))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output',required=True); p.add_argument('--resume',action='store_true'); p.add_argument('--smoke',action='store_true'); p.add_argument('--workers',type=int,default=2); p.add_argument('--reps',type=int,default=3); p.add_argument('--seconds',type=int,default=300); p.add_argument('--seed',type=int,default=4000); p.add_argument('--sigma',type=float,default=.15)
    a=p.parse_args()
    if a.workers<1 or a.reps<2 or a.seconds<1 or a.seed<0 or not math.isfinite(a.sigma) or not 0<=a.sigma<=.5: p.error('invalid settings')
    out=Path(a.output); out.mkdir(parents=True,exist_ok=True)
    settings=dict(reps=a.reps,seconds=a.seconds,seed=a.seed,sigma=a.sigma,smoke=a.smoke,dt=.5,warmup_min=0,protocol='screening-v1')
    config=out/'settings.json'; raw=out/'runs.csv'; rows=[]
    if a.resume:
        if not config.exists() or json.loads(config.read_text())!=settings: p.error('resume requires identical experiment settings')
        if raw.exists():
            with raw.open() as f:
                rows=[{k:(None if v=='' else float(v) if k in ('speed','warning','headway','accidents_per_hour','mean_delay_all_s') else int(v) if k=='seed' else v) for k,v in r.items()} for r in csv.DictReader(f)]
    else:
        if config.exists() or raw.exists(): p.error('choose fresh output or --resume')
        config.write_text(json.dumps(settings,indent=2))
    jobs=[(Scenario(f'{v}_{w}_{h}',speed=v,warning=w,headway=h,sigma=a.sigma),a.seed+i,a.seconds/3600,0,.5) for v,w,h in design(a.smoke) for i in range(a.reps)]
    expected={(j[0].speed,j[0].warning,j[0].headway,j[1]) for j in jobs}; done={key(r) for r in rows}
    if len(done)!=len(rows) or not done<=expected: p.error('invalid checkpoint keys')
    def checkpoint():
        if not rows: return
        write_csv(raw,rows); summary=summarize(rows); write_csv(out/'summary.csv',summary)
        complete=[r for r in summary if r['n']==a.reps]; ranked=rank(complete)
        (out/'decision.json').write_text(json.dumps(dict(completed=len(rows),total=len(jobs),best_screening_candidate=ranked[0] if ranked else None,final_policy=None,note='Short empty-start pilot; not a calibrated or validated optimum.'),indent=2))
    start=time.monotonic(); initial=len(rows)
    checkpoint()
    with ProcessPoolExecutor(max_workers=a.workers) as pool:
        futures=[pool.submit(run_one,j) for j in jobs if (j[0].speed,j[0].warning,j[0].headway,j[1]) not in done]
        for f in as_completed(futures):
            rows.append(f.result()); checkpoint(); elapsed=time.monotonic()-start; eta=elapsed/(len(rows)-initial)*(len(jobs)-len(rows)); print(f'{len(rows)}/{len(jobs)} | {rows[-1]["name"]} | ETA ~{eta:.0f}s',flush=True)
    print('Screening complete:',out,flush=True)

if __name__=='__main__': main()
