"""One-sided Page–Hinkley and moving average, each updated causally."""

import math
from collections import deque

WARMUP = 128
WINDOW = 16
SLACK = 0.10


class Scores:
    def __init__(self):
        self.n = 0
        self.mean = 0.0
        self.ph = 0.0
        self.window = deque()
        self.window_sum = 0.0
        self.reference = None

    def update(self, value):
        """Return PH and window scores, or None during the shared warm-up."""
        if not math.isfinite(value):
            raise ValueError("读数必须为有限数")
        self.n += 1
        self.mean += (value - self.mean) / self.n
        self.ph = max(0.0, self.ph + value - self.mean - SLACK)
        if len(self.window) == WINDOW:
            self.window_sum -= self.window.popleft()
        self.window.append(value)
        self.window_sum += value
        if self.n == WARMUP:
            self.reference = self.mean
        if self.n <= WARMUP:
            return None
        return self.ph, self.window_sum / WINDOW - self.reference
