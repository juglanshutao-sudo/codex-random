"""Only measure the two shelf-adjacent cells in a hand-drawn grid."""
from collections import deque

layout = (".....", "..#..", "..#..", "..#..", ".....")
start, end = (1, 2), (3, 2)
queue = deque([(start, 0)])
seen = {start}
while queue:
    (x, y), distance = queue.popleft()
    if (x, y) == end:
        print(f"grid=5x5 start={start} end={end} manhattan=2 walk={distance}")
        break
    for dx, dy in ((0, 1), (0, -1), (-1, 0), (1, 0)):
        point = (x + dx, y + dy)
        a, b = point
        if 0 <= a < 5 and 0 <= b < 5 and layout[b][a] == "." and point not in seen:
            seen.add(point)
            queue.append((point, distance + 1))
