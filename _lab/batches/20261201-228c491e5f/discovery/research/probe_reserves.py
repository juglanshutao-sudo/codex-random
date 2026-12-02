"""Back-up feasibility checks for a landmark bound and a tie-aware rank metric."""
import bisect
import collections
import json
import math
import random

side = 21
blocked = {(10, y) for y in range(side-1)}
def distances(start):
    queue = collections.deque([start])
    cost = {start: 0}
    while queue:
        x, y = queue.popleft()
        for point in ((x+1,y), (x-1,y), (x,y+1), (x,y-1)):
            if min(point) >= 0 and max(point) < side and point not in blocked and point not in cost:
                cost[point] = cost[(x,y)] + 1
                queue.append(point)
    return cost

source, target, landmark = (6,4), (14,4), (0,0)
dt, dl = distances(target), distances(landmark)
graph = {"exact":dt[source], "manhattan":8, "landmark_bound":abs(dl[source]-dl[target])}
data = [0] * 900 + list(range(1,101))
p, size = 0.89, 35
reservoir = random.Random(168).sample(data, size)
guess = sorted(reservoir)[math.ceil(p*size)-1]
left, right = bisect.bisect_left(data, guess)/len(data), bisect.bisect_right(data, guess)/len(data)
print(json.dumps({"grid": graph, "rank_probe": {"p":p, "sample_quantile":guess, "admissible_rank_interval":[left,right],
      "tie_aware_rank_error":max(0,left-p,p-right),"upper_endpoint_error":abs(right-p)}}, indent=2))
