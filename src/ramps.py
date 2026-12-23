"""FIFO ramp queue; failed merge attempts never discard an arrival."""
from collections import deque
from dataclasses import replace
from .idm import State
from .mobil import Vehicle, Policy, neighbors, gap, accel

class RampQueue:
    def __init__(self): self.waiting=deque()
    def enqueue(self, arrival):
        if self.waiting and arrival.generated_s<self.waiting[-1].generated_s: raise ValueError('arrival order')
        self.waiting.append(arrival)
    def __len__(self): return len(self.waiting)
    def attempt(self, t, x, traffic, lanes=(0,), entry_speed=15., policy=Policy(), speed_limit=float('inf')):
        if not self.waiting or self.waiting[0].generated_s>t: return None
        d=self.waiting[0]
        for lane in lanes:
            ego=Vehicle(d,State(x,min(entry_speed,d.desired_speed_mps,speed_limit)),lane)
            front,rear=neighbors(ego,traffic,lane)
            if gap(ego,front)<=d.standstill_gap_m+policy.merge_headway*ego.state.v: continue
            if rear is not None and (gap(rear,ego)<=rear.driver.standstill_gap_m+policy.merge_headway*rear.state.v or accel(rear,ego,policy,speed_limit)<-policy.safe_braking): continue
            self.waiting.popleft()
            return replace(ego,driver=replace(d,merged_s=t))
        return None
