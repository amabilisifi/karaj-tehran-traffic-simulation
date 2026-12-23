from experiments.calibrate import stats, summarize
from src.simulation import Simulation, Settings

def test_stats():
    r=stats([1,2,3]); assert r['mean']==2 and r['sd']==1 and r['lo']<0 and r['hi']>4

def test_noise_override():
    sim=Simulation(Settings(1,0),42,arrivals=[],noise_sigma=0)
    assert sim.noise.sigma==0 and sim.noise.step(1)==0

def test_grouping():
    rows=[dict(sigma=s,accidents=0,accidents_per_hour=0,mean_delay_all_s=1) for s in [0,0,.1,.1]]
    assert len(summarize(rows))==2 and all(r['all_zero'] for r in summarize(rows))
