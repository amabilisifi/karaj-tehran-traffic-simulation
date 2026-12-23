"""Generate reproducible arrival-only diagnostics, not traffic simulation results."""
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from src.arrivals import load_demand,rate,sample_times

def main():
    d=load_demand(); out=Path('outputs/demand'); out.mkdir(parents=True,exist_ok=True)
    rows=[]; fig,ax=plt.subplots(figsize=(10,5)); t=np.linspace(0,12,241)
    for i,(name,r) in enumerate(d['entrances'].items()):
        lo,hi=r['min_vph'],r['max_vph']; rng=np.random.default_rng(2026+i)
        counts=np.array([len(sample_times(rng,lo,hi)) for _ in range(200)])
        rows.append(dict(origin=name,expected=6*(lo+hi),mean=counts.mean(),variance=counts.var(ddof=1)))
        ax.plot(t,rate(t,lo,hi),label=name)
    ax.set(xlabel='Simulation hour',ylabel='Vehicles/hour',title='Synthetic entrance demand'); ax.legend(ncol=3,fontsize=8); fig.tight_layout(); fig.savefig(out/'rates.png',dpi=160); plt.close(fig)
    pd.DataFrame(rows).to_csv(out/'counts.csv',index=False); print(pd.DataFrame(rows).to_string(index=False))
if __name__=='__main__': main()
