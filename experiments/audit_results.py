"""Verify archived runs and regenerate report grid evidence."""
from pathlib import Path
import csv, collections, statistics, math
import matplotlib.pyplot as plt
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
def read(p):
    with p.open() as f: return list(csv.DictReader(f))
def main():
    groups={}
    for folder,expected in [('reduced-grid',81),('validation-final',36)]:
        rows=read(ROOT/'results'/folder/'runs.csv'); assert len(rows)==expected
        assert len({(r['name'],r['seed']) for r in rows})==expected
        assert all(int(r['generated'])==sum(int(r[k]) for k in ('exited','active','queued')) for r in rows)
        print(folder,len(rows),'runs;',sum(int(r['accidents']) for r in rows),'incidents; conservation OK')
        groups[folder]=rows
    g=collections.defaultdict(list)
    for r in groups['reduced-grid']: g[tuple(float(r[k]) for k in ('speed','warning','headway'))].append(r)
    assert len(g)==27 and all(len(v)==3 for v in g.values())
    lines=[]; fig,axes=plt.subplots(1,3,figsize=(10,3.4),layout='constrained'); vmax=max(statistics.mean(float(r['mean_delay_all_s']) for r in v) for v in g.values())
    for ax,s in zip(axes,[80,100,120]):
        z=np.zeros((3,3))
        for i,h in enumerate([1,1.75,2.5]):
            for j,w in enumerate([300,600,1000]):
                v=g[s,w,h]; d=[float(r['mean_delay_all_s']) for r in v]; m=statistics.mean(d); sd=statistics.stdev(d); k=sum(int(r['accidents']) for r in v); z[i,j]=m
                lines.append(f'{s} & {w} & {h:g} & {m:.3f} & {sd:.3f} & {k} & {4*k:.1f} '+r'\\')
                ax.text(j,i,f'{m:.1f}',ha='center',va='center',color='white' if m>vmax*.55 else 'black',fontsize=8)
        im=ax.imshow(z,vmin=0,vmax=vmax,cmap='Blues'); ax.set_title(f'{s} km/h'); ax.set_xticks(range(3),[300,600,1000]); ax.set_yticks(range(3),[1,1.75,2.5]); ax.set_xlabel('Warning (m)')
    axes[0].set_ylabel('Headway (s)'); fig.colorbar(im,ax=axes,label='Mean delay (s)'); fig.savefig(ROOT/'report/figures/grid.png',dpi=180); plt.close(fig)
    (ROOT/'report/data/grid_table.tex').write_text('\n'.join(lines)+'\n')
if __name__=='__main__': main()
