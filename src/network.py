"""Directed, eastbound highway geometry in SI units."""
from dataclasses import dataclass
from pathlib import Path
from bisect import bisect_right
import math
import yaml

@dataclass(frozen=True)
class Segment:
    id: str
    start_m: float
    end_m: float
    lanes: int

@dataclass(frozen=True)
class Ramp:
    id: str
    node: str
    x_m: float
    direction: str
    lanes: int

@dataclass(frozen=True)
class Network:
    length_m: float
    segments: tuple[Segment, ...]
    ramps: tuple[Ramp, ...]

    def __post_init__(self):
        if not math.isfinite(self.length_m) or self.length_m <= 0 or not self.segments:
            raise ValueError('Invalid road length or empty segments')
        end = 0
        for s in self.segments:
            if s.start_m != end or not math.isfinite(s.end_m) or s.end_m <= end or type(s.lanes) is not int or s.lanes < 1:
                raise ValueError(f'Invalid segment: {s}')
            end = s.end_m
        if end != self.length_m:
            raise ValueError('Segments must cover entire road')
        for items in (self.segments, self.ramps):
            if len({r.id for r in items}) != len(items):
                raise ValueError('Duplicate IDs')
        for r in self.ramps:
            if not 0 <= r.x_m < self.length_m or r.direction not in ('in','out') or type(r.lanes) is not int or r.lanes < 1 or (r.direction == 'out' and r.x_m == 0):
                raise ValueError(f'Invalid ramp: {r}')
            x = math.nextafter(r.x_m, -math.inf) if r.direction == 'out' else r.x_m
            if r.lanes > self.segment_at(x).lanes:
                raise ValueError('Ramp has too many connecting lanes')

    @property
    def entrances(self):
        return tuple(r for r in self.ramps if r.direction == 'in')

    @property
    def exits(self):
        return tuple(r for r in self.ramps if r.direction == 'out')

    def segment_at(self, x_m):
        """Half-open segments; road endpoint is outside the active network."""
        if not 0 <= x_m < self.length_m:
            raise ValueError('Position outside active road')
        return self.segments[bisect_right([s.start_m for s in self.segments], x_m)-1]

    def destinations(self, entrance_id):
        """Strictly downstream exits, plus the terminal boundary sink."""
        origin = next((r for r in self.entrances if r.id == entrance_id), None)
        if origin is None:
            raise KeyError(entrance_id)
        return tuple(r.id for r in self.exits if r.x_m > origin.x_m) + ('terminal',)

    def connection_lanes(self, ramp_id):
        """Rightmost connecting lanes; lane zero is rightmost."""
        r = next(r for r in self.ramps if r.id == ramp_id)
        return tuple(range(r.lanes))


def load_network(path=None):
    path = Path(path) if path is not None else Path(__file__).resolve().parents[1] / 'config/network.yaml'
    with path.open(encoding='utf-8') as f:
        d = yaml.safe_load(f)
    return Network(d['length_m'], tuple(Segment(**s) for s in d['segments']), tuple(Ramp(**r) for r in d['ramps']))
