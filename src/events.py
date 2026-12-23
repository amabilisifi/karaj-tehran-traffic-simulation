"""Stable event priority queue."""
import heapq
from itertools import count

class EventQueue:
    def __init__(self):
        self.heap=[]; self.sequence=count()
    def push(self,t,kind,payload):
        heapq.heappush(self.heap,(t,next(self.sequence),kind,payload))
    def due(self,t):
        while self.heap and self.heap[0][0]<=t:
            time,_,kind,payload=heapq.heappop(self.heap)
            yield time,kind,payload
