"""Vehicle ledger; no generated vehicle is silently discarded."""
from dataclasses import dataclass, asdict
from statistics import mean

@dataclass
class Trip:
    id:int
    origin:str
    destination:str
    kind:str
    generated:float
    origin_x:float
    free_speed:float
    merged:float|None=None
    end:float|None=None
    actual_exit:str|None=None
    x:float=0.
    missed:int=0
    def row(self,horizon):
        elapsed=(self.end if self.end is not None else horizon)-self.generated
        distance=max(0.,self.x-self.origin_x)
        return dict(asdict(self),status='exited' if self.end is not None else 'queued' if self.merged is None else 'active',elapsed_s=elapsed,delay_s=elapsed-distance/self.free_speed,queue_s=(self.merged if self.merged is not None else horizon)-self.generated)

def summarize(trips,horizon,warmup,incidents):
    rows=[v.row(horizon) for v in trips if v.generated>=warmup]
    completed=[r for r in rows if r['status']=='exited']
    n=sum(warmup<=r.start<horizon for r in incidents)
    return dict(generated=len(rows),exited=len(completed),queued=sum(r['status']=='queued' for r in rows),active=sum(r['status']=='active' for r in rows),mean_delay_all_s=mean(r['delay_s'] for r in rows) if rows else None,mean_delay_completed_s=mean(r['delay_s'] for r in completed) if completed else None,accidents=n,accidents_per_hour=n*3600/(horizon-warmup),missed_exits=sum(r['missed'] for r in rows))
