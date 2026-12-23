from src.simulation import Simulation,Settings
from src.arrivals import generate_arrivals
from src.events import EventQueue
from src.metrics import Trip

def test_event_order():
    q=EventQueue(); q.push(2,'a',1); q.push(1,'a',2); q.push(1,'a',3)
    assert [x[2] for x in q.due(1)]==[2,3]
    assert [x[2] for x in q.due(2)]==[1]

def test_queued_delay():
    t=Trip(1,'a','b','car',2,100,20,x=100)
    assert t.row(10)['delay_s']==8

def test_integration_conservation_and_reproducibility():
    s=Settings(horizon=15,warmup=0)
    a=Simulation(s,42); b=Simulation(s,42)
    r=a.run(); assert r==b.run(); assert r['generated']>0
    assert r['generated']==r['queued']+r['active']+r['exited']
    assert all(v.state.v>=0 for v in a.active.values())
