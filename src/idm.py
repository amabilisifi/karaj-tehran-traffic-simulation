"""Longitudinal dynamics in SI units; front-bumper coordinates."""
from dataclasses import dataclass
from collections import deque
from math import sqrt, isfinite, inf
from itertools import pairwise
from os import environ

# Opt-in until integrated benchmarks demonstrate a benefit.
if environ.get("TRAFFIC_NUMBA") == "1":
    from numba import njit
else:
    def njit(**kwargs):
        return lambda f: f

@dataclass(frozen=True)
class State:
    x: float
    v: float

class History:
    def __init__(self, t, state, horizon=3.0):
        if horizon <= 0: raise ValueError('horizon')
        self.horizon = horizon
        self.samples = deque([(t,state)])
    def append(self,t,state):
        if t <= self.samples[-1][0]: raise ValueError('non-increasing time')
        self.samples.append((t,state))
        while len(self.samples)>2 and self.samples[1][0]<=t-self.horizon:
            self.samples.popleft()
    def at(self,t):
        if t>self.samples[-1][0]+1e-9: raise ValueError('future perception')
        if t<=self.samples[0][0]: return self.samples[0][1]
        for (a,p),(b,q) in pairwise(self.samples):
            if t<=b:
                w=(t-a)/(b-a)
                return State(p.x+w*(q.x-p.x),p.v+w*(q.v-p.v))
        return self.samples[-1][1]

def acceleration(v, desired, a, b, headway, s0, emergency, gap=inf, closing=0., noise=0.):
    if not all(isfinite(x) and x>0 for x in (desired,a,b,headway,s0,emergency)) or emergency<b or v<0:
        raise ValueError('invalid IDM parameters')
    return _acceleration_kernel(v, desired, a, b, headway, s0, emergency, gap, closing, noise)

@njit(cache=True, fastmath=False)
def _acceleration_kernel(v, desired, a, b, headway, s0, emergency, gap, closing, noise):
    if gap<=0: return -emergency
    target=s0+max(0.,v*headway+v*closing/(2*sqrt(a*b)))
    raw=a*(1-(v/desired)**4-(target/gap)**2)+noise
    return min(a,max(-emergency,raw))

def delayed_acceleration(t, driver, ego, leader=None, leader_length=0., speed_limit=inf, emergency=9., noise=0.):
    now=ego.at(t); past=ego.at(t-driver.reaction_s)
    gap,closing=inf,0.
    if leader is not None:
        other=leader.at(t-driver.reaction_s)
        gap=other.x-past.x-leader_length
        closing=past.v-other.v
    return acceleration(now.v,min(driver.desired_speed_mps,speed_limit),driver.acceleration_mps2,driver.braking_mps2,driver.headway_s,driver.standstill_gap_m,emergency,gap,closing,noise)

def advance(state, acc, dt=.5, speed_cap=inf):
    if dt<=0 or speed_cap<0 or state.v<0: raise ValueError('invalid step')
    x, v = _advance_kernel(state.x, state.v, acc, dt, speed_cap)
    return State(x,v)

@njit(cache=True, fastmath=False)
def _advance_kernel(x, old_v, acc, dt, speed_cap):
    v=max(0.,min(old_v+acc*dt,speed_cap))
    return x+(old_v+v)*dt/2,v
