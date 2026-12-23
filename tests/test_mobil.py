from dataclasses import replace
from src.arrivals import Arrival
from src.idm import State
from src.mobil import Vehicle, evaluate, choose_lane, resolve_changes, exit_target, next_exit
from src.ramps import RampQueue
from src.network import load_network

def driver(i,t=0): return Arrival(i,t,'ferdis','terminal','car',4.5,33.,2.,3.,.8,1.5,2.)
def car(i,x,v,l): return Vehicle(driver(i),State(x,v),l)
def test_overtake():
    ego=car(1,100,25,0); slow=car(2,120,10,0)
    assert choose_lane(ego,[ego,slow],2)==1

def test_unsafe():
    ego=car(1,100,20,0); rear=car(2,94,30,1)
    assert not evaluate(ego,[ego,rear],1)[0]
    assert choose_lane(ego,[ego,rear],2,1)==0

def test_mandatory_adjacent():
    ego=car(1,100,20,3)
    assert exit_target(ego,400,300)==0
    assert choose_lane(ego,[ego],4,0)==2
    assert exit_target(ego,401,300) is None

def test_conflict():
    a,b=car(1,100,20,0),car(2,100,20,2)
    result=resolve_changes([b,a],{1:1,2:1})
    assert {v.id:v.lane for v in result}=={1:1,2:2}

def test_fifo():
    q=RampQueue(); q.enqueue(driver(1)); q.enqueue(driver(2,1))
    assert q.attempt(2,100,[car(3,110,10,0)]) is None and len(q)==2
    assert q.attempt(3,100,[]).driver.merged_s==3
    assert q.attempt(4,100,[]).id==2 and len(q)==0

def test_next_exit():
    n=load_network(); exits=sorted(n.exits,key=lambda r:r.x_m)
    assert next_exit(n,exits[0].id)==exits[1].id
    assert next_exit(n,exits[-1].id)=='terminal'
