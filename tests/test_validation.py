from src.mobil import LaneIndex, neighbors
from src.simulation import Simulation, Settings
from src.idm import State, advance, acceleration
from src.metrics import Trip
from test_mobil import car
import random
import pytest

def test_index_equivalence():
    rng=random.Random(42)
    traffic=[car(i,rng.randrange(20),20,rng.randrange(4)) for i in range(100)]
    index=LaneIndex(traffic)
    for ego in traffic:
        for lane in range(4): assert neighbors(ego,index,lane)==neighbors(ego,traffic,lane)

def test_free_motion_convergence():
    for dt in (.5,.25):
        state=State(0,0)
        for _ in range(round(120/dt)):
            state=advance(state,acceleration(state.v,30,2,3,1.5,2,9),dt)
        assert state.v==pytest.approx(30,abs=.01)

def test_delay_baseline():
    sim=Simulation(Settings(horizon=10,warmup=0,speed_kmh=120),42)
    sim.run()
    assert sim.trips
    assert all(t.free_speed==pytest.approx(120/3.6) for t in sim.trips.values())

def test_time_step_conservation():
    results=[Simulation(Settings(horizon=30,warmup=0,dt=dt),42).run() for dt in (.5,.25)]
    assert results[0]['generated']==results[1]['generated']
    for r in results: assert r['generated']==r['active']+r['queued']+r['exited']
