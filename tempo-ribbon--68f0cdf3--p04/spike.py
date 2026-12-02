"""V0: known monotone ramp, so each amplitude directly encodes reference time."""
import math
from alignment import linear, dtw, error_stats

n = 24
reference = list(range(n))
truth = [j + 4 * math.sin(math.pi * j / (n-1)) for j in range(n)]
print("method,cells,squared_cost,mean_absolute_time_error")
for name, result in [("linear", linear(reference, truth)),
                     ("r2", dtw(reference, truth, 2)),
                     ("r6", dtw(reference, truth, 6)),
                     ("full", dtw(reference, truth))]:
    print(name, result.cells, result.squared_cost,
          error_stats(truth, result.reference_times(n))[0], sep=",")
