"""Snapshot-based lane change and merge decisions, SI units, lane 0 rightmost."""
from dataclasses import dataclass, replace
from math import inf
from .idm import State, acceleration

@dataclass(frozen=True)
class Vehicle:
    driver: object
    state: State
    lane: int
    @property
    def id(self): return self.driver.id

@dataclass(frozen=True)
class Policy:
    politeness: float = .2
    threshold: float = .2
    safe_braking: float = 3.
    emergency: float = 9.
    merge_headway: float = 1.5


def neighbors(ego, traffic, lane):
    others=[v for v in traffic if v.id!=ego.id and v.lane==lane]
    front=min((v for v in others if v.state.x>=ego.state.x),key=lambda v:v.state.x,default=None)
    rear=max((v for v in others if v.state.x<ego.state.x),key=lambda v:v.state.x,default=None)
    return front,rear


def gap(follower, leader):
    return inf if leader is None else leader.state.x-leader.driver.length_m-follower.state.x


def accel(v, leader, policy, speed_limit=inf):
    if v is None: return 0.
    d=v.driver
    return acceleration(v.state.v,min(d.desired_speed_mps,speed_limit),d.acceleration_mps2,d.braking_mps2,d.headway_s,d.standstill_gap_m,policy.emergency,gap(v,leader),0. if leader is None else v.state.v-leader.state.v)


def evaluate(ego, traffic, target, policy=Policy(), speed_limit=inf):
    old_front,old_rear=neighbors(ego,traffic,ego.lane)
    front,rear=neighbors(ego,traffic,target)
    safe=gap(ego,front)>0 and (rear is None or (gap(rear,ego)>0 and accel(rear,ego,policy,speed_limit)>=-policy.safe_braking))
    gain=accel(ego,front,policy,speed_limit)-accel(ego,old_front,policy,speed_limit)
    gain+=policy.politeness*(accel(old_rear,old_front,policy,speed_limit)-accel(old_rear,ego,policy,speed_limit)+accel(rear,ego,policy,speed_limit)-accel(rear,front,policy,speed_limit))
    return safe,gain


def choose_lane(ego, traffic, lanes, mandatory_target=None, blocked=(), policy=Policy(), speed_limit=inf):
    candidates=[l for l in (ego.lane-1,ego.lane+1) if 0<=l<lanes and l not in blocked]
    if mandatory_target is not None:
        candidates=[l for l in candidates if abs(l-mandatory_target)<abs(ego.lane-mandatory_target)]
    scored=[]
    for l in candidates:
        safe,gain=evaluate(ego,traffic,l,policy,speed_limit)
        if safe and (mandatory_target is not None or gain>policy.threshold): scored.append((gain,-l,l))
    return max(scored)[2] if scored else ego.lane


def resolve_changes(traffic, proposals, policy=Policy()):
    """Deterministic conflict arbitration; proposals computed from original snapshot."""
    current={v.id:v for v in traffic}
    for vid,target in sorted(proposals.items()):
        ego=current[vid]
        if abs(target-ego.lane)!=1 or target<0: continue
        if evaluate(ego,list(current.values()),target,policy)[0]: current[vid]=replace(ego,lane=target)
    return tuple(current[v.id] for v in traffic)


def exit_target(vehicle, exit_x, warning_m, exit_lanes=(0,)):
    if 0<=exit_x-vehicle.state.x<=warning_m:
        return min(exit_lanes,key=lambda l:abs(l-vehicle.lane))
    return None


def next_exit(network, destination):
    if destination=='terminal': return 'terminal'
    exits=sorted(network.exits,key=lambda r:r.x_m)
    idx=next(i for i,r in enumerate(exits) if r.id==destination)
    return exits[idx+1].id if idx+1<len(exits) else 'terminal'
