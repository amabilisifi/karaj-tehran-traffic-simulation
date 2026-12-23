from src.simulation import Simulation, Settings
from collections import Counter

def test_sampling_independent_and_fixed_cohort():
    sim=Simulation(Settings(horizon=60,warmup=0),42)
    result=sim.run()
    counts=Counter(r['id'] for r in sim.trajectory)
    assert 0<len(counts)<=20 and max(counts.values())>2
    queues={r['time_s'] for r in sim.samples if r['kind']=='queue'}
    segments={r['time_s'] for r in sim.samples if r['kind']=='segment'}
    assert len(queues)>len(segments) and max(queues)==max(segments)==60
    other=Simulation(Settings(horizon=60,warmup=0,trajectory_count=0,queue_sample_s=30),42)
    assert result==other.run()
