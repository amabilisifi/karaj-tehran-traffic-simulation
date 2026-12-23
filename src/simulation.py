"""Reference hybrid engine; correctness-first, not optimized for grid search."""
from dataclasses import dataclass, replace
from math import inf, ceil
from bisect import bisect_right
import numpy as np
from .network import load_network
from .arrivals import generate_arrivals, load_demand
from .idm import State, History, delayed_acceleration, advance, acceleration
from .mobil import Vehicle, Policy, LaneIndex, choose_lane, resolve_changes, neighbors, exit_target, next_exit
from .ramps import RampQueue
from .incidents import Footprint, IncidentManager
from .enforcement import Enforcement, DriverNoise, load_safety
from .events import EventQueue
from .metrics import Trip, summarize

@dataclass(frozen=True)
class Settings:
    horizon:float=43200.
    warmup:float=1800.
    dt:float=.5
    speed_kmh:float=100.
    warning_m:float=600.
    headway:float=1.5
    sample_s:float=30.
    queue_sample_s:float=5.
    trajectory_sample_s:float=1.
    trajectory_count:int=20
    def __post_init__(self):
        if not (0<=self.warmup<self.horizon and min(self.dt,self.speed_kmh,self.warning_m,self.headway,self.sample_s,self.queue_sample_s,self.trajectory_sample_s)>0 and self.trajectory_count>=0): raise ValueError('settings')

class Simulation:
    def __init__(self,settings=Settings(),seed=42,network=None,demand=None,arrivals=None,noise_sigma=None,cameras_enabled=True):
        self.s=settings; self.seed=seed; self.network=network or load_network(); self.policy=Policy()
        self.segment_starts=tuple(seg.start_m for seg in self.network.segments); self.connection_cache={r.id:self.network.connection_lanes(r.id) for r in self.network.ramps}; self.next_segments={a.id:b for a,b in zip(self.network.segments,self.network.segments[1:])}; self.road_end=np.nextafter(self.network.length_m,0)
        self.ramps={r.id:r for r in self.network.ramps}; self.queues={r.id:RampQueue() for r in self.network.entrances}
        self.events=EventQueue(); self.trips={}; self.active={}; self.history={}; self.samples=[]; self.trajectory=[]
        cameras,noise=load_safety(); noise=dict(noise)
        if noise_sigma is not None: noise["sigma"]=noise_sigma
        self.enforcement=Enforcement(cameras if cameras_enabled else (),seed+100); self.noise=DriverNoise(seed+200,**noise); self.incidents=IncidentManager(np.random.default_rng(seed+300),self.network.length_m)
        if arrivals is None: arrivals=generate_arrivals(seed,demand or load_demand(network=self.network),self.network,horizon=settings.horizon)
        for a in arrivals:
            if 0<=a.generated_s<settings.horizon: self.events.push(a.generated_s,'arrival',replace(a,headway_s=settings.headway))
    def segment(self,x): return self.network.segments[bisect_right(self.segment_starts,min(x,self.road_end))-1]
    def blocked(self,l,x,y,t): return self.incidents.blocked(l,x,y,t)
    def run(self):
        s=self.s; limit=s.speed_kmh/3.6; next_sample=next_queue=next_trajectory=0.; tracked=set()
        completed=0
        for k in range(ceil(s.horizon/s.dt)):
            t=k*s.dt; dt=min(s.dt,s.horizon-t); end=t+dt
            self.incidents.expire(t)
            for _,kind,a in self.events.due(t):
                r=self.ramps[a.origin]; self.queues[a.origin].enqueue(a); self.trips[a.id]=Trip(a.id,a.origin,a.destination,a.kind,a.generated_s,r.x_m,limit,x=r.x_m)
            for rid,q in self.queues.items():
                if not q: continue
                r=self.ramps[rid]; lanes=tuple(l for l in self.connection_cache[rid] if not self.blocked(l,r.x_m-12,r.x_m,t))
                v=q.attempt(t,r.x_m,list(self.active.values()),lanes,policy=self.policy,speed_limit=limit)
                if v:
                    self.active[v.id]=v; self.history[v.id]=History(t,v.state,horizon=max(3.,v.driver.reaction_s+s.dt)); self.trips[v.id].merged=t
            frozen=set().union(*(r.vehicles for r in self.incidents.records if r.active))
            snapshot=list(self.active.values()); index=LaneIndex(snapshot); proposals={}
            for v in snapshot:
                if v.id in frozen: continue
                seg=self.segment(v.state.x); target=None
                dest=self.ramps.get(v.driver.destination)
                if dest: target=exit_target(v,dest.x_m,s.warning_m,self.connection_cache[dest.id])
                upcoming=self.next_segments.get(seg.id)
                if upcoming and seg.end_m-v.state.x<=s.warning_m and v.lane>=upcoming.lanes: target=upcoming.lanes-1
                blocked=tuple(l for l in range(seg.lanes) if self.blocked(l,v.state.x-v.driver.length_m,v.state.x+max(30.,v.state.v*3),t))
                if v.lane in blocked and target is None:
                    options=[l for l in range(seg.lanes) if l not in blocked]; target=min(options,key=lambda l:abs(l-v.lane)) if options else None
                lane=choose_lane(v,index,seg.lanes,target,blocked,self.policy,limit)
                if lane!=v.lane: proposals[v.id]=lane
            changed=resolve_changes(snapshot,proposals,self.policy); old_lanes={v.id:v.lane for v in snapshot}; updated={}; changed_index=LaneIndex(changed)
            for v in changed:
                if v.id in frozen: state=State(v.state.x,0.)
                else:
                    leader,_=neighbors(v,changed_index,v.lane)
                    acc=delayed_acceleration(t,v.driver,self.history[v.id],self.history[leader.id] if leader else None,leader.driver.length_m if leader else 0.,limit,noise=self.noise.step(v.id))
                    # A closed lane or disappearing lane acts as a stationary virtual obstacle.
                    barriers=[r.closures[v.lane][0] for r in self.incidents.records if r.active and v.lane in r.closures and r.closures[v.lane][0]>=v.state.x]
                    seg=self.segment(v.state.x); nxt=self.next_segments.get(seg.id)
                    if nxt and v.lane>=nxt.lanes: barriers.append(seg.end_m)
                    if barriers:
                        gap=min(barriers)-v.state.x; d=v.driver
                        acc=min(acc,acceleration(v.state.v,min(limit,d.desired_speed_mps),d.acceleration_mps2,d.braking_mps2,d.headway_s,d.standstill_gap_m,9.,gap,v.state.v))
                    acc=self.enforcement.acceleration(v.id,v.state.x,v.state.v,acc,dt); state=advance(v.state,acc,dt)
                    if barriers and state.x>=min(barriers): state=State(max(v.state.x,min(barriers)-.001),0.)
                updated[v.id]=replace(v,state=state)
            footprints=[Footprint(v.id,v.state.x,v.driver.length_m,tuple({v.lane,old_lanes[v.id]})) for v in updated.values()]
            for incident in self.incidents.register(end,footprints):
                for vid in incident.vehicles & updated.keys():
                    v=updated[vid]; updated[vid]=replace(v,state=State(v.state.x,0.))
            frozen=set().union(*(r.vehicles for r in self.incidents.records if r.active))
            for vid,v in list(updated.items()):
                trip=self.trips[vid]; prev=self.active[vid].state.x; dest=self.ramps.get(v.driver.destination); exit_id=None; xexit=self.network.length_m
                while dest and prev<=dest.x_m<=v.state.x and vid not in frozen:
                    if v.lane in self.connection_cache[dest.id]: exit_id=dest.id; xexit=dest.x_m; break
                    trip.missed+=1; v=replace(v,driver=replace(v.driver,destination=next_exit(self.network,dest.id))); dest=self.ramps.get(v.driver.destination)
                if v.state.x>=self.network.length_m and vid not in frozen and exit_id is None: exit_id='terminal'
                if exit_id:
                    trip.x=xexit; trip.end=t+dt*max(0.,min(1.,(xexit-prev)/max(1e-12,v.state.x-prev))); trip.actual_exit=exit_id; completed+=1; updated.pop(vid); self.history.pop(vid); self.noise.remove(vid)
                else:
                    if v.state.x>=self.network.length_m: v=replace(v,state=State(np.nextafter(self.network.length_m,0),0.))
                    trip.x=v.state.x; updated[vid]=v; self.history[vid].append(end,v.state)
            self.active=updated
            if end>=next_queue or k==ceil(s.horizon/s.dt)-1:
                for rid,q in self.queues.items(): self.samples.append(dict(time_s=end,kind='queue',id=rid,lane=-1,count=len(q),speed_mps=None))
                next_queue=end+s.queue_sample_s
            if end>=next_sample or k==ceil(s.horizon/s.dt)-1:
                buckets={}
                for v in updated.values():
                    if v.state.x<self.network.length_m:
                        buckets.setdefault((self.segment(v.state.x).id,v.lane),[]).append(v.state.v)
                for seg in self.network.segments:
                    for lane in range(seg.lanes):
                        speeds=buckets.get((seg.id,lane),[])
                        self.samples.append(dict(time_s=end,kind='segment',id=seg.id,lane=lane,count=len(speeds),speed_mps=float(np.mean(speeds)) if speeds else None))
                next_sample=end+s.sample_s
            if s.trajectory_count and (end>=next_trajectory or k==ceil(s.horizon/s.dt)-1):
                if len(tracked)<s.trajectory_count:
                    tracked.update(sorted(updated.keys()-tracked)[:s.trajectory_count-len(tracked)])
                for vid in sorted(tracked & updated.keys()):
                    v=updated[vid]; self.trajectory.append(dict(time_s=end,id=v.id,x_m=v.state.x,speed_mps=v.state.v,lane=v.lane))
                next_trajectory=end+s.trajectory_sample_s
            assert len(self.trips)==len(updated)+sum(map(len,self.queues.values()))+completed
        # Arrivals in the final fractional interval are still queued at the horizon.
        for _,_,a in self.events.due(s.horizon):
            r=self.ramps[a.origin]; self.queues[a.origin].enqueue(a); self.trips[a.id]=Trip(a.id,a.origin,a.destination,a.kind,a.generated_s,r.x_m,limit,x=r.x_m)
        return summarize(self.trips.values(),s.horizon,s.warmup,self.incidents.records)
