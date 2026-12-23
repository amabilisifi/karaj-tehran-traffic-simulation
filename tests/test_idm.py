from types import SimpleNamespace
import pytest
from src.idm import State,History,acceleration,delayed_acceleration,advance

def test_free():
    assert acceleration(0,30,2,3,1.5,2,9)==2
    assert acceleration(30,30,2,3,1.5,2,9)==0

def test_equilibrium():
    v=15; gap=(2+v*1.5)/(1-(v/30)**4)**.5
    assert acceleration(v,30,2,3,1.5,2,9,gap)==pytest.approx(0,abs=1e-12)

def test_emergency():
    assert acceleration(20,30,2,3,1.5,2,9,0)==-9
    assert acceleration(20,30,2,3,1.5,2,9,.01,20)==-9

def test_history():
    h=History(0,State(0,10)); h.append(.5,State(5,8))
    assert h.at(.25)==State(2.5,9)
    assert h.at(-1)==State(0,10)
    with pytest.raises(ValueError): h.at(1)

def test_delayed_braking():
    d=SimpleNamespace(reaction_s=1.,desired_speed_mps=30,acceleration_mps2=2,braking_mps2=3,headway_s=1.5,standstill_gap_m=2)
    e=History(0,State(0,20)); l=History(0,State(50,20))
    e.append(1,State(20,20)); l.append(1,State(65,10))
    a=delayed_acceleration(1,d,e,l,4.5)
    e.append(2,State(40,20)); l.append(2,State(70,0))
    assert delayed_acceleration(2,d,e,l,4.5)<a

def test_step():
    assert advance(State(0,10),2)==State(5.25,11)
    assert advance(State(0,1),-9)==State(.25,0)
    assert advance(State(0,20),2,speed_cap=15)==State(8.75,15)
