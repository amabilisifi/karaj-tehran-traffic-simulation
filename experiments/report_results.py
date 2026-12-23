"""Build plots and a LaTeX evidence table from an actual single-run export."""
import argparse,csv,json
from collections import Counter,defaultdict
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

def read(path):
    with path.open(newline='') as f: return list(csv.DictReader(f))

def build(run,out):
    run,out=Path(run),Path(out); out.mkdir(parents=True,exist_ok=True)
    summary=json.loads((run/'summary.json').read_text()); trips=read(run/'trips.csv'); samples=read(run/'samples.csv'); trajectory=read(run/'trajectory.csv')
    generated=Counter(r['origin'] for r in trips); merged=Counter(r['origin'] for r in trips if r['merged']); exited=Counter(r['actual_exit'] for r in trips if r['status']=='exited'); queued=Counter(r['origin'] for r in trips if r['status']=='queued')
    with (out/'ramp_counts.csv').open('w',newline='') as f:
        w=csv.writer(f); w.writerow(['ramp','generated','entered_queue','merged','still_queued','exited_here']); w.writerows((k,generated[k],generated[k],merged[k],queued[k],exited[k]) for k in sorted(set(generated)|set(exited)))
    def plot(rows,key,y,name,ylabel,scale=1):
        groups=defaultdict(list)
        for r in rows:
            if r[y]!='': groups[key(r)].append((float(r['time_s'])/60,float(r[y])*scale))
        fig,ax=plt.subplots(figsize=(8,4.2))
        for k,points in sorted(groups.items()):
            points.sort(); ax.plot(*zip(*points),label=str(k),linewidth=1,marker="." if len(points)<3 else None,drawstyle="steps-post" if name in ("ramp_queues.png","segment_occupancy.png") else "default")
        ax.set(xlabel='Time (min)',ylabel=ylabel); ax.grid(alpha=.2)
        if groups: ax.legend(fontsize=6,ncol=2 if len(groups)<=20 else 3)
        else: ax.text(.5,.5,"No recorded observations",transform=ax.transAxes,ha="center")
        if name in ("ramp_queues.png","segment_occupancy.png"):
            from matplotlib.ticker import MaxNLocator
            ax.yaxis.set_major_locator(MaxNLocator(integer=True)); ax.set_ylim(bottom=0)
        fig.tight_layout(); fig.savefig(out/name,dpi=160); plt.close(fig)
    plot([r for r in samples if r['kind']=='queue'],lambda r:r['id'],'count','ramp_queues.png','Queued vehicles')
    plot([r for r in samples if r['kind']=='segment'],lambda r:r['id']+' / '+r['lane'],'count','segment_occupancy.png','Vehicles per lane')
    plot(trajectory,lambda r:r['id'],'speed_mps','speed_time.png','Speed (km/h)',3.6)
    plot(trajectory,lambda r:r['id'],'x_m','space_time.png','Position (km)',.001)
    lines=[r'\begin{tabular}{lr}\toprule Metric & Observed value \\ \midrule']
    for k in ('generated','exited','queued','active','mean_delay_all_s','accidents','accidents_per_hour'):
        v=summary[k]; val='N/A' if v is None else f'{v:.4f}' if isinstance(v,float) else str(v)
        lines.append(k.replace('_',r'\_')+' & '+val+r' \\')
    lines.append(r'\bottomrule\end{tabular}'); (out/'observed.tex').write_text('\n'.join(lines))
    (out/'provenance.json').write_text(json.dumps({'source':str(run.resolve()),'summary':summary,'scope':'Trip counts include warm-up; summary excludes warm-up cohort. Segment occupancy is not a measured bottleneck queue.'},indent=2))

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--run',required=True); p.add_argument('--output',default='report/generated'); a=p.parse_args(); build(a.run,a.output)
if __name__=='__main__': main()
