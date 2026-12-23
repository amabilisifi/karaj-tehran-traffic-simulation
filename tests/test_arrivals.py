import numpy as np
from src.arrivals import rate,sample_times,load_demand,generate_arrivals
from src.network import load_network

def test_rate():
    assert np.allclose(rate([0,3,6,9,12],100,300),[100,200,300,200,100])

def test_poisson_moments():
    rng=np.random.default_rng(42)
    counts=np.array([len(sample_times(rng,10,30)) for _ in range(2000)])
    assert abs(counts.mean()-240)<2
    assert abs(counts.var()-240)<30

def test_marks_and_routes():
    d=load_demand(); n=load_network(); d['duration_h']=.1
    a=generate_arrivals(42,d,n)
    assert a==generate_arrivals(42,d,n)
    assert a!=generate_arrivals(43,d,n)
    assert len({e.id for e in a})==len(a)
    assert {e.origin for e in a}==set(d['entrances'])
    assert all(e.destination in n.destinations(e.origin) and e.merged_s is None and .2<=e.reaction_s<=3 for e in a)
    assert all(0<=e.generated_s<360 for e in a)
    assert all(a[i].generated_s<=a[i+1].generated_s for i in range(len(a)-1))
    assert all((e.length_m==12 and 80<=e.desired_speed_mps*3.6<=100) if e.kind=='truck' else (e.length_m==4.5 and 100<=e.desired_speed_mps*3.6<=120) for e in a)


def test_horizon_prefix_preserves_marks_and_ids():
    d=load_demand(); d['duration_h']=.1
    full=generate_arrivals(42,d)
    for horizon in (0,30,180,360):
        assert generate_arrivals(42,d,horizon=horizon)==[a for a in full if a.generated_s<horizon]
