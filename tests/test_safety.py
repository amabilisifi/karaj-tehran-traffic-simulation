import numpy as np
from src.incidents import Footprint, collision_groups, IncidentManager
from src.enforcement import Camera, Enforcement, DriverNoise, load_safety

def test_contact_chain():
    assert collision_groups([Footprint(1,10,5,(0,)),Footprint(2,15,5,(0,)),Footprint(3,20,5,(0,)),Footprint(4,15,5,(1,))])==[frozenset({1,2,3})]

def test_shared_lane():
    assert collision_groups([Footprint(1,10,5,(0,1)),Footprint(2,11,5,(1,))])==[frozenset({1,2})]

def test_incident_lifecycle():
    m=IncidentManager(np.random.default_rng(1)); v=[Footprint(1,100,5,(0,)),Footprint(2,104,5,(0,))]
    r=m.register(0,v)[0]; assert 600<=r.clear<=1800; assert r.closures[0][1]-r.closures[0][0]==100
    assert m.register(1,v)==[] and len(m.records)==1
    assert m.blocked(0,90,100,1) and not m.blocked(1,90,100,1)
    assert m.expire(r.clear)==[r] and not m.blocked(0,90,100,r.clear)

def test_secondary_contact():
    m=IncidentManager(np.random.default_rng(2)); m.register(0,[Footprint(1,100,5,(0,)),Footprint(2,104,5,(0,))]); m.register(1,[Footprint(3,110,5,(0,)),Footprint(4,114,5,(0,))]); assert len(m.records)==1 and m.records[0].vehicles=={1,2,3,4}

def test_camera_gradual():
    c=Camera('c',100,50,20,1,2); e=Enforcement([c],1)
    assert e.acceleration(1,100,30,1,.5)==-2
    assert abs(e.acceleration(1,100,20.2,1,.5)+.4)<1e-9
    assert e.acceleration(1,200,30,1,.5)==1
    assert Enforcement([Camera('c',100,50,20,0,2)],1).acceleration(1,100,30,1,.5)==1

def test_noise():
    a=DriverNoise(1); b=DriverNoise(1); x=[]; y=[]
    for _ in range(5000): x.append(a.step(1)); y.append(a.step(2)); assert x[-1]==b.step(1)
    assert max(map(abs,x))<=.5 and .7<np.corrcoef(x[:-1],x[1:])[0,1]<.9 and abs(np.corrcoef(x,y)[0,1])<.1
    assert len(load_safety()[0])==2
