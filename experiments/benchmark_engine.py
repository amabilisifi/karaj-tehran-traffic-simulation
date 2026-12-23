"""Measure actual wall time and optionally profile the integrated engine."""
import argparse, cProfile, json, time
from src.simulation import Simulation, Settings

def main():
    p=argparse.ArgumentParser(); p.add_argument('--seconds',type=float,default=60); p.add_argument('--profile',action='store_true'); a=p.parse_args()
    sim=Simulation(Settings(horizon=a.seconds,warmup=0),seed=42)
    start=time.perf_counter(); profiler=cProfile.Profile()
    result=profiler.runcall(sim.run) if a.profile else sim.run()
    print(json.dumps({'wall_s':time.perf_counter()-start,'horizon_s':a.seconds,'summary':result},indent=2))
    if a.profile: profiler.print_stats(sort='cumulative')
if __name__=='__main__': main()
