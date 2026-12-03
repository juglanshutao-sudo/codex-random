"""取排序样本的中位数。"""


def median(values):
    points = sorted(values)
    if not points:
        raise ValueError("样本为空")
    middle = len(points) // 2
    if len(points) % 2:
        return points[middle]
    return (points[middle - 1] + points[middle]) / 2
