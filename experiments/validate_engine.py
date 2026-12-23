"""Short paired time-step experiment and isolated neighbor benchmark."""
import csv, time, random
from pathlib import Path
from src.simulation import Simulation, Settings
from src.mobil import LaneIndex, neighbors, Vehicle
from src.idm import State
from src.arrivals import Arrival

def main():
    out=Path('outputs/validation'); out.mkdir(parents=True,exist_ok=True)
    rows=[]
    for dt in (.5,.25):
        sim=Simulation(Settings(horizon=60,warmup=0,dt=dt),42)
        start=time.perf_counter(); r=sim.run(); rows.append(dict(dt=dt,wall_s=time.perf_counter()-start,**r))
    with (out/'time_step.csv').open('w') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    rng=random.Random(42); traffic=[Vehicle(Arrival(i,0,'ferdis','terminal','car',4.5,33,2,3,.8,1.5,2),State(rng.random()*32000,20),i%4) for i in range(2000)]
    times={}
    for name in ('scan','index'):
        start=time.perf_counter(); source=traffic if name=='scan' else LaneIndex(traffic)
        result=[neighbors(v,source,l) for v in traffic for l in range(4)]
        times[name]=time.perf_counter()-start
        if name=='scan': reference=result
        else: assert reference==result
    with (out/'neighbor_benchmark.csv').open('w') as f:
        w=csv.writer(f); w.writerow(['method','wall_s']); w.writerows(times.items())
    print(rows,times)
if __name__=='__main__': main()
