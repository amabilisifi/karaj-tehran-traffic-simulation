from dataclasses import replace
import pytest
from src.network import load_network

@pytest.fixture
def net(): return load_network()

def test_baseline(net):
    assert net.length_m == 32000
    assert len(net.segments) == len(net.entrances) == len(net.exits) == 9
    assert [s.end_m for s in net.segments] == [5300,8000,12500,17000,20000,23000,26000,29000,32000]
    assert [s.lanes for s in net.segments] == [4]*8+[3]
    assert [r.x_m for r in net.exits] == [5300,8000,12500,17000,20000,23000,26000,29000,31500]
    assert net.connection_lanes('vardavard_in') == net.connection_lanes('vardavard_out') == (0,1)

@pytest.mark.parametrize('x',[-1,32000,float('nan')])
def test_outside(net,x):
    with pytest.raises(ValueError): net.segment_at(x)

def test_boundary(net):
    assert net.segment_at(28999.9).lanes == 4
    assert net.segment_at(29000).lanes == 3

def test_routes(net):
    for r in net.entrances:
        assert net.destinations(r.id) == tuple(e.id for e in net.exits if e.x_m > r.x_m)+('terminal',)
    assert net.destinations('jenah_in') == ('sharif_out','terminal')
    with pytest.raises(KeyError): net.destinations('sharif_in')

def test_invalid_geometry(net):
    with pytest.raises(ValueError): replace(net,segments=(replace(net.segments[0],end_m=5000),)+net.segments[1:])
    with pytest.raises(ValueError): replace(net,ramps=net.ramps+(net.ramps[0],))
    with pytest.raises(ValueError): replace(net,ramps=(replace(net.ramps[0],lanes=5),)+net.ramps[1:])
