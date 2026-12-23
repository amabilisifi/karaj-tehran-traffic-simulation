"""Checkpointed calibration and policy experiments; no automatic safety certification."""
import argparse, csv, json, time
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor, as_completed
from itertools import product
from experiments.final_validation import run_one, summarize
from experiments.scenarios import Scenario
from experiments.calibrate import write_csv


def design(mode, sigma):
    if mode=='calibration':
        return [Scenario(f'sigma_{s:g}',sigma=s) for s in (0,.05,.1,.15,.2,.25,.3,.4,.5)]
    policies = product(range(80,121,10),range(300,1001,100),[1+i*.25 for i in range(7)]) if mode=='grid' else [(80,300,1),(80,1000,1),(100,300,1),(100,1000,1),(100,600,1.5)]
    return [Scenario(f'{v}_{w}_{h:g}',speed=v,warning=w,headway=h,sigma=sigma) for v,w,h in policies]


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--mode',choices=['calibration','shortlist','grid'],required=True)
    p.add_argument('--seconds',type=int,default=1800); p.add_argument('--warmup',type=int,default=300)
    p.add_argument('--reps',type=int,default=3); p.add_argument('--seed',type=int,default=6000)
    p.add_argument('--sigma',type=float,default=.15); p.add_argument('--workers',type=int,default=2)
    p.add_argument('--output',required=True); p.add_argument('--resume',action='store_true'); a=p.parse_args()
    if not (0<=a.warmup<a.seconds and a.reps>=2 and a.workers>=1 and a.seed>=0 and 0<=a.sigma<=.5): p.error('invalid settings')
    out=Path(a.output); out.mkdir(parents=True,exist_ok=True); config=out/'settings.json'; raw=out/'runs.csv'
    settings={k:v for k,v in vars(a).items() if k not in ('output','resume','workers')}; settings['protocol']='extended-v1'; rows=[]
    if a.resume:
        if not config.exists() or json.loads(config.read_text())!=settings: p.error('resume requires identical settings')
        if raw.exists():
            with raw.open() as f: rows=[{k:v if k=='name' else float(v) if v else None for k,v in r.items()} for r in csv.DictReader(f)]
    else:
        if config.exists() or raw.exists(): p.error('use fresh output or --resume')
        config.write_text(json.dumps(settings,indent=2))
    jobs=[(s,.5,a.seed+i,a.seconds,a.warmup) for s in design(a.mode,a.sigma) for i in range(a.reps)]
    done={(r['name'],r['seed']) for r in rows}; expected={(j[0].name,j[2]) for j in jobs}
    if len(done)!=len(rows) or not done<=expected: p.error('invalid checkpoint')
    def save():
        if not rows:return
        write_csv(raw,rows); summary=summarize(rows); write_csv(out/'summary.csv',summary)
        complete=[r for r in summary if r['n']==a.reps and r['common_delay_s_mean'] is not None]
        eligible=[r for r in complete if r['poisson_upper95']<=2]
        result=dict(completed=len(rows),total=len(jobs),conditional_candidates=sorted(eligible,key=lambda r:r['common_delay_s_mean']) if a.mode!='calibration' else eligible,final_policy=None,note='Conditional Poisson screening only; independent confirmation and calibration required.')
        tmp=out/'decision.tmp'; tmp.write_text(json.dumps(result,indent=2)); tmp.replace(out/'decision.json')
    start=time.monotonic(); initial=len(rows); save()
    with ProcessPoolExecutor(max_workers=a.workers) as pool:
        fs=[pool.submit(run_one,j) for j in jobs if (j[0].name,j[2]) not in done]
        for f in as_completed(fs):
            rows.append(f.result()); save(); eta=(time.monotonic()-start)/(len(rows)-initial)*(len(jobs)-len(rows)); print(f'{len(rows)}/{len(jobs)} {rows[-1]["name"]} ETA {eta:.0f}s',flush=True)
if __name__=='__main__': main()
