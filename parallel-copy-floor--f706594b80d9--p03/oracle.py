"""Uniform-cost scalar copy oracle. This module is independent of both emitters."""
from collections import deque


class Oracle:
    def __init__(self, width, scratch=1):
        if not 1 <= width <= 4 or scratch not in (0, 1):
            raise ValueError("exact search supports 1..4 registers and 0 or 1 scratch")
        self.width = width
        start = tuple(range(width + scratch))
        self.parents = {start: None}
        self.goals = {}
        queue = deque([start])
        while queue:
            state = queue.popleft()
            goal = state[:width]
            if max(goal) < width:
                self.goals.setdefault(goal, state)
            for dst in range(len(state)):
                for src, value in enumerate(state):
                    if state[dst] == value:
                        continue
                    result = state[:dst] + (value,) + state[dst + 1:]
                    if result not in self.parents:
                        self.parents[result] = (state, (dst, src))
                        queue.append(result)

    def witness(self, goal):
        state = self.goals.get(tuple(goal))
        if state is None:
            return None
        moves = []
        while self.parents[state] is not None:
            state, move = self.parents[state]
            moves.append(move)
        return list(reversed(moves))
