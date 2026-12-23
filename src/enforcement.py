"""Camera encounters and independent per-driver AR(1) acceleration noise."""
from dataclasses import dataclass
from math import sqrt
import numpy as np

@dataclass(frozen=True)
class Camera:
    id: str
    x_m: float
    radius_m: float
    limit_mps: float
    probability: float
    braking_mps2: float
    def __post_init__(self):
        if not (self.radius_m>0 and self.limit_mps>0 and 0<=self.probability<=1 and self.braking_mps2>0): raise ValueError('invalid camera')

class Enforcement:
    def __init__(self,cameras,seed):
        self.cameras=tuple(cameras); self.seed=seed; self.decisions={}
    def acceleration(self,vehicle_id,x,v,base,dt):
        if dt<=0: raise ValueError('dt')
        result=base
        for index,c in enumerate(self.cameras):
            key=(vehicle_id,index)
            if abs(x-c.x_m)>c.radius_m:
                self.decisions.pop(key,None); continue
            if v<=c.limit_mps: continue
            if key not in self.decisions:
                rng=np.random.default_rng(np.random.SeedSequence([self.seed,vehicle_id,index])); self.decisions[key]=rng.random()<c.probability
            if self.decisions[key]: result=min(result,-min(c.braking_mps2,(v-c.limit_mps)/dt))
        return result

class DriverNoise:
    def __init__(self,seed,rho=.8,sigma=.15,maximum=.5):
        if not (-1<rho<1 and sigma>=0 and maximum>=0): raise ValueError('invalid noise')
        self.seed=seed; self.rho=rho; self.sigma=sigma; self.maximum=maximum; self.states={}; self.rngs={}
    def step(self,vehicle_id):
        if vehicle_id not in self.rngs:
            self.rngs[vehicle_id]=np.random.default_rng(np.random.SeedSequence([self.seed,vehicle_id])); self.states[vehicle_id]=0.
        z=self.rngs[vehicle_id].normal(); value=self.rho*self.states[vehicle_id]+self.sigma*sqrt(1-self.rho**2)*z
        self.states[vehicle_id]=float(np.clip(value,-self.maximum,self.maximum)); return self.states[vehicle_id]
    def remove(self,vehicle_id):
        self.states.pop(vehicle_id,None); self.rngs.pop(vehicle_id,None)

def load_safety(path=None):
    from pathlib import Path
    import yaml
    path=Path(path) if path else Path(__file__).resolve().parents[1]/'config/safety.yaml'
    with path.open() as f: data=yaml.safe_load(f)
    return tuple(Camera(**c) for c in data['cameras']), data['noise']
