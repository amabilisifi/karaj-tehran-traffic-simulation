"""Physical contact detection and incident lifecycle (SI units)."""
from dataclasses import dataclass
from collections import defaultdict

@dataclass(frozen=True)
class Footprint:
    id: int
    front: float
    length: float
    lanes: tuple[int, ...]


def collision_groups(vehicles):
    """Connected components of overlapping closed intervals, including lane changes."""
    by_lane = defaultdict(list)
    graph = defaultdict(set)
    for v in vehicles:
        if v.length <= 0: raise ValueError('invalid length')
        for lane in set(v.lanes): by_lane[lane].append(v)
    for items in by_lane.values():
        active = []
        for v in sorted(items, key=lambda v: v.front-v.length):
            active = [u for u in active if u.front >= v.front-v.length]
            for u in active:
                graph[u.id].add(v.id); graph[v.id].add(u.id)
            active.append(v)
    groups=[]
    while graph:
        stack=[next(iter(graph))]; group=set()
        while stack:
            i=stack.pop()
            if i in group: continue
            group.add(i); stack.extend(graph.pop(i, ()))
        groups.append(frozenset(group))
    return sorted(groups,key=min)

@dataclass
class Incident:
    id: int
    start: float
    clear: float
    vehicles: set
    closures: dict
    active: bool = True

class IncidentManager:
    def __init__(self, rng, road_length=32000):
        self.rng=rng; self.road_length=road_length; self.records=[]
    def expire(self,t):
        cleared=[]
        for r in self.records:
            if r.active and r.clear<=t:
                r.active=False; cleared.append(r)
        return cleared
    def register(self,t,vehicles):
        self.expire(t)
        lookup={v.id:v for v in vehicles}; changed=[]
        for group in collision_groups(lookup.values()):
            members=[lookup[i] for i in group]; lanes=set(l for v in members for l in v.lanes)
            center=sum(v.front-v.length/2 for v in members)/len(members)
            lo=max(0,min(center-50,self.road_length-100)); hi=min(self.road_length,lo+100)
            related=[r for r in self.records if r.active and (r.vehicles & group or any(l in r.closures and r.closures[l][0]<=hi and lo<=r.closures[l][1] for l in lanes))]
            if related:
                r=related[0]
                if group<=r.vehicles and len(related)==1: continue
                for other in related[1:]:
                    r.vehicles.update(other.vehicles); r.clear=max(r.clear,other.clear); other.active=False
                    for l,(a,b) in other.closures.items():
                        x,y=r.closures.get(l,(a,b)); r.closures[l]=(min(a,x),max(b,y))
                r.vehicles.update(group)
                for l in lanes:
                    a,b=r.closures.get(l,(lo,hi)); r.closures[l]=(min(a,lo),max(b,hi))
            else:
                r=Incident(len(self.records),t,t+float(self.rng.uniform(600,1800)),set(group),{l:(lo,hi) for l in lanes}); self.records.append(r)
            changed.append(r)
        return changed
    def blocked(self,lane,start,end,t):
        return any(r.active and r.start<=t<r.clear and lane in r.closures and r.closures[lane][0]<=end and start<=r.closures[lane][1] for r in self.records)
