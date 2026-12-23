"""Independent-seed pilot validation with a common reference speed."""
import argparse, csv, json, time
from dataclasses import replace
from pathlib import Path
from statistics import mean
from concurrent.futures import ProcessPoolExecutor, as_completed
from scipy.stats import chi2
from experiments.scenarios import Scenario, demand_for
from experiments.calibrate import stats, write_csv
from src.simulation import Simulation, Settings


def design(smoke=False):
    b=Scenario('candidate',speed=80,warning=300,headway=1)
    cases=[(b,.5),(replace(b,name='warning600',warning=600),.5),(replace(b,name='warning1000',warning=1000),.5),(Scenario('baseline'),.5),(replace(b,name='speed100',speed=100),.5),(replace(b,name='dt025'),.25)]
    for field,values in [('trucks',(.05,.25)),('reaction',(.8,1.2)),('sigma',(0.,.3))]:
        cases.extend((replace(b,name=f'{field}_{v}',**{field:v}),.5) for v in values)
    return [cases[0],cases[5]] if smoke else cases


def common_delay(trips,horizon,warmup,reference=100):
    rows=[t.row(horizon) for t in trips if t.generated>=warmup]
    return mean(r['elapsed_s']-max(0,r['x']-r['origin_x'])/(reference/3.6) for r in rows) if rows else None


def run_one(job):
    s,dt,seed,seconds,warmup=job; start=time.monotonic()
    sim=Simulation(Settings(seconds,warmup,dt,s.speed,s.warning,s.headway,trajectory_count=0),seed,demand=demand_for(s),noise_sigma=s.sigma,cameras_enabled=s.cameras)
    r=sim.run()
    assert r['generated']==r['exited']+r['active']+r['queued']
    return dict(name=s.name,seed=seed,dt=dt,speed=s.speed,warning=s.warning,headway=s.headway,trucks=s.trucks,reaction=s.reaction,sigma=s.sigma,exposure_h=(seconds-warmup)/3600,wall_s=time.monotonic()-start,**r,common_delay_s=common_delay(sim.trips.values(),seconds,warmup))


def summarize(rows):
    result=[]; base={r['seed']:r for r in rows if r['name']=='candidate'}
    for name in sorted({r['name'] for r in rows}):
        g=[r for r in rows if r['name']==name]; n=sum(r['accidents'] for r in g); exposure=sum(r['exposure_h'] for r in g)
        row=dict(name=name,n=len(g),accidents=n,exposure_h=exposure,rate=n/exposure,poisson_upper95=float(chi2.ppf(.95,2*(n+1))/2/exposure))
        for k in ('mean_delay_all_s','common_delay_s','exited','accidents_per_hour'):
            vals=[r[k] for r in g if r[k] is not None]; diffs=[r[k]-base[r['seed']][k] for r in g if r['seed'] in base and r[k] is not None and base[r['seed']][k] is not None]
            for prefix,v in [(k,vals),(k+'_delta',diffs)]:
                row.update({prefix+'_'+a:b for a,b in (stats(v) if v else dict(mean=None,sd=None,lo=None,hi=None)).items()})
        result.append(row)
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--seconds',type=int,default=600); p.add_argument('--warmup',type=int,default=0); p.add_argument('--reps',type=int,default=3); p.add_argument('--seed',type=int,default=5000); p.add_argument('--workers',type=int,default=2); p.add_argument('--smoke',action='store_true'); p.add_argument('--output',required=True); p.add_argument('--resume',action='store_true'); a=p.parse_args()
    if not (0<=a.warmup<a.seconds and a.reps>=2 and a.workers>=1 and a.seed>=0): p.error('invalid settings')
    out=Path(a.output); out.mkdir(parents=True,exist_ok=True); config=out/'settings.json'; raw=out/'runs.csv'; settings={k:v for k,v in vars(a).items() if k not in ('output','resume','workers')}; settings['reference_kmh']=100; rows=[]
    if a.resume:
        if not config.exists() or json.loads(config.read_text())!=settings: p.error('resume requires identical settings')
        if raw.exists():
            with raw.open() as f: rows=[{k:v if k=='name' else float(v) if v else None for k,v in r.items()} for r in csv.DictReader(f)]
    else:
        if config.exists() or raw.exists(): p.error('use fresh output or --resume')
        config.write_text(json.dumps(settings,indent=2))
    jobs=[(s,dt,a.seed+i,a.seconds,a.warmup) for s,dt in design(a.smoke) for i in range(a.reps)]; done={(r['name'],r['seed']) for r in rows}
    if len(done)!=len(rows) or not done<={(j[0].name,j[2]) for j in jobs}: p.error('invalid checkpoint')
    with ProcessPoolExecutor(max_workers=a.workers) as pool:
        fs=[pool.submit(run_one,j) for j in jobs if (j[0].name,j[2]) not in done]
        for f in as_completed(fs):
            rows.append(f.result()); write_csv(raw,rows); write_csv(out/'summary.csv',summarize(rows)); print(f'{len(rows)}/{len(jobs)} {rows[-1]["name"]}',flush=True)
    write_csv(out/'summary.csv',summarize(rows))
if __name__=='__main__': main()
