"""The two-method classroom contract. cancellation is an optional engine hook."""
from abc import ABC, abstractmethod
from threading import Event

class Agent(ABC):
    def __init__(self):
        self.cancel = Event()
        self.stats = {}
        self._plan_view = None
        self.planning_origin = None

    def visualisePlan(self, actions):
        """Show only this candidate path; a no-op without a UI listener."""
        if self._plan_view is not None:
            self._plan_view(list(actions), self.planning_origin, False)

    def planReady(self, actions):
        """Publish the selected complete plan or bounded batch."""
        if self._plan_view is not None:
            self._plan_view(list(actions), self.planning_origin, True)

    @abstractmethod
    def init(self, agentPosition, foodPositions, gridWorld):
        pass

    @abstractmethod
    def nextAction(self, agentPosition, foodPositions):
        pass


def manhattan(a, b):
    return abs(a[0]-b[0]) + abs(a[1]-b[1])
