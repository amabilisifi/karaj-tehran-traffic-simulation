"""Independent NHPP arrival events; all event times and vehicle properties in SI."""
from dataclasses import dataclass
from pathlib import Path
import numpy as np
import yaml
from .network import load_network

@dataclass(frozen=True, slots=True)
class Arrival:
    id: int
    generated_s: float
    origin: str
    destination: str
    kind: str
    length_m: float
    desired_speed_mps: float
    acceleration_mps2: float
    braking_mps2: float
    reaction_s: float
    headway_s: float
    standstill_gap_m: float
    merged_s: float | None = None

def rate(t_h, lo, hi, duration_h=12):
    return lo + (hi-lo)*(1-abs(2*np.asarray(t_h)/duration_h-1))

def sample_times(rng, lo, hi, duration_h=12):
    """Exact thinning via Poisson candidate count and uniform candidate times."""
    if not (0 < lo <= hi and duration_h > 0 and np.isfinite([lo,hi,duration_h]).all()):
        raise ValueError('Invalid rate or duration')
    t = rng.uniform(0,duration_h,rng.poisson(hi*duration_h))
    return np.sort(t[rng.random(len(t)) < rate(t,lo,hi,duration_h)/hi])*3600

def load_demand(path=None, network=None):
    network = network or load_network()
    path = Path(path) if path else Path(__file__).resolve().parents[1]/'config/demand.yaml'
    with path.open() as f: d=yaml.safe_load(f)
    if set(d['entrances']) != {r.id for r in network.entrances}: raise ValueError('Every entrance must have demand')
    for key in ('duration_h','headway_s','standstill_gap_m','reaction_min_s','reaction_max_s'):
        if not np.isfinite(d[key]) or d[key]<=0: raise ValueError(key)
    if not 0<=d['truck_probability']<=1 or d['reaction_min_s']>=d['reaction_max_s']: raise ValueError('Invalid driver settings')
    for origin,row in d['entrances'].items():
        lo,hi=row['min_vph'],row['max_vph']; od=row['od']; p=list(od.values())
        if not (0<lo<=hi and np.isfinite([lo,hi]).all()): raise ValueError(origin)
        if not od or not set(od)<=set(network.destinations(origin))-{'terminal'} or not np.isfinite(p).all() or min(p)<0 or not np.isclose(sum(p),1,rtol=0,atol=1e-10): raise ValueError('Invalid OD: '+origin)
    return d

def generate_arrivals(seed, demand=None, network=None, *, horizon=None):
    network=network or load_network(); d=load_demand(network=network) if demand is None else demand
    events=[]; offset=0
    for i,r in enumerate(network.entrances):
        time_rng, mark_rng = [np.random.default_rng(s) for s in np.random.SeedSequence([seed,i]).spawn(2)]
        row=d['entrances'][r.id]; times=sample_times(time_rng,row['min_vph'],row['max_vph'],d['duration_h']); od=row['od']
        for j,t in enumerate(times):
            if horizon is not None and t>=horizon: break
            truck=mark_rng.random()<d['truck_probability']; mu,sd=(1.2,.15) if truck else (.8,.2)
            reaction=mark_rng.normal(mu,sd)
            while not d['reaction_min_s']<=reaction<=d['reaction_max_s']: reaction=mark_rng.normal(mu,sd)
            events.append(Arrival(offset+j,float(t),r.id,str(mark_rng.choice(list(od),p=list(od.values()))),'truck' if truck else 'car',12 if truck else 4.5,float(mark_rng.uniform(*( (80,100) if truck else (100,120)))/3.6),float(mark_rng.uniform(*((.5,1) if truck else (1,3)))),float(mark_rng.uniform(*((2,4) if truck else (3,6)))),float(np.clip(reaction*d.get("reaction_scale",1.),d["reaction_min_s"],d["reaction_max_s"])),d['headway_s'],d['standstill_gap_m']))
        offset+=len(times)
    return sorted(events,key=lambda e:(e.generated_s,e.id))
