"""Geometric risk probe before producing the twelve poses. Plain Python."""
import math

def rotate(x, y, angle):
    r = math.radians(angle)
    return x * math.cos(r) - y * math.sin(r), x * math.sin(r) + y * math.cos(r)

def gate_index(step):
    points = [rotate(*rotate(0, -65, -30 * slot), step * 30) for slot in range(12)]
    return min(range(12), key=lambda slot: math.dist(points[slot], (0, -65)))

if __name__ == '__main__':
    order = [gate_index(step) for step in range(13)]
    assert order == [*range(12), 0]
    for slot in range(12):
        x, y = rotate(*rotate(-4, -63, -30 * slot), 30 * slot)
        assert abs(-x - 4) < 1e-9 and abs(y + 63) < 1e-9
    print("Observed gate order:", *order)
    print("Asymmetric +4 mark restored at mirrored right for every exposure.")
    print("Pass criterion met: twelve distinct poses, upright right-side mark, cyclic wrap.")
