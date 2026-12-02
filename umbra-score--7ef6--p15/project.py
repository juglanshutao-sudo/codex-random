"""Project flat occluder geometry onto a parallel receiver."""
from bisect import bisect_right
from dataclasses import dataclass
import math

from score import Key, Occluder, Score, ScoreError


MAX_MAGNIFICATION = 64
MAX_SAMPLES = 8_192
MIN_SPLIT_SECONDS = 1e-9


@dataclass(frozen=True)
class Pose:
    x: float
    y: float
    scale: float
    angle: float


@dataclass(frozen=True)
class Projection:
    pose: Pose
    gap: float
    magnification: float
    offset: tuple[float, float]
    object_scale: float


@dataclass(frozen=True)
class IntervalError:
    pixels: float
    occluder: str
    start: float
    end: float


@dataclass(frozen=True)
class Sample:
    time: float
    projections: tuple[Projection, ...]


@dataclass(frozen=True)
class Scene:
    score: Score
    times: tuple[float, ...]
    poses: tuple[tuple[Pose, ...], ...]
    worst_error: IntervalError
    base_worst_error: IntervalError
    base_samples: int


def mix(a, b, fraction):
    return a + (b - a) * fraction


def sample(keys, t):
    left_index = bisect_right(keys, t, key=lambda key: key.t) - 1
    left = keys[left_index]
    if t == left.t:
        return left
    right = keys[left_index + 1]
    u = (t - left.t) / (right.t - left.t)
    return Key(t, tuple(mix(a, b, u) for a, b in zip(left.position, right.position)),
               mix(left.angle, right.angle, u), mix(left.scale, right.scale, u))


def projection_at(score: Score, occluder: Occluder, t: float):
    lx, ly, lz = sample(score.lamp, t).position
    blocker = sample(occluder.keys, t)
    bx, by, bz = blocker.position
    sz = score.screen.z
    where = f"occluder {occluder.name!r} at {t:g}s"
    if not lz < bz < sz:
        raise ScoreError(f"{where}: plane order requires lamp.z < object.z < screen.z "
                         f"(got {lz:g}, {bz:g}, {sz:g})")
    gap = bz - lz
    ratio = (sz - lz) / gap
    if ratio > MAX_MAGNIFICATION:
        raise ScoreError(f"{where}: magnification {ratio:.4g} exceeds {MAX_MAGNIFICATION}; "
                         "move the occluder away from the lamp")
    offset = bx - lx, by - ly
    pose = Pose(lx + ratio * offset[0], ly + ratio * offset[1],
                ratio * blocker.scale, blocker.angle)
    return Projection(pose, gap, ratio, offset, blocker.scale)


def pose_at(score: Score, occluder: Occluder, t: float):
    return projection_at(score, occluder, t).pose


def segment_error(left: Projection, right: Projection, radius: float):
    normalizer = max(left.gap, right.gap)
    a, b = left.gap / normalizer, right.gap / normalizer
    delta_m = abs(right.magnification - left.magnification)
    translate = math.hypot(*(b * x - a * y for x, y in zip(left.offset, right.offset)))
    scale = abs(b * left.object_scale - a * right.object_scale)
    # The maximum of u(1-u)/((1-u)*a + u*b) occurs at sqrt(a)/(sqrt(a)+sqrt(b)).
    return delta_m * (translate + scale * radius) / (math.sqrt(a) + math.sqrt(b)) ** 2



def authored_times(score, occluder=None):
    objects = score.occluders if occluder is None else (occluder,)
    return {key.t for keys in (score.lamp, *(obj.keys for obj in objects)) for key in keys}


def score_sample(score, t):
    return Sample(t, tuple(projection_at(score, obj, t) for obj in score.occluders))


def interval_error(left, right, contours):
    pixels, name = max((segment_error(a, b, radius), name)
                       for (name, radius), a, b in zip(contours, left.projections, right.projections))
    return IntervalError(pixels, name, left.time, right.time)


def refine(score, base):
    contours = tuple((obj.name, max(math.hypot(x, y) for x, y in obj.points))
                     for obj in score.occluders)
    initial_errors = [interval_error(a, b, contours) for a, b in zip(base, base[1:])]
    base_worst = max(initial_errors, key=lambda entry: entry.pixels)
    worst = IntervalError(0, base_worst.occluder, base[0].time, base[1].time)
    refined = [base[0]]
    additions = 0

    for right, base_error in zip(base[1:], initial_errors):
        pending = [(right, base_error)]
        while pending:
            a = refined[-1]
            b, error = pending[-1]
            if error.pixels <= score.tolerance_px:
                if error.pixels > worst.pixels:
                    worst = error
                refined.append(b)
                pending.pop()
                continue
            midpoint = (a.time + b.time) / 2
            if (len(base) + additions >= MAX_SAMPLES
                    or midpoint - a.time < MIN_SPLIT_SECONDS
                    or b.time - midpoint < MIN_SPLIT_SECONDS):
                raise ScoreError(
                    f"cannot meet {score.tolerance_px:g} px projection tolerance for "
                    f"{error.occluder!r} at {a.time:.9g}–{b.time:.9g}s "
                    f"(bound {error.pixels:.4g} px, budget {MAX_SAMPLES:,} samples); "
                    "raise tolerance_px or reduce movement toward the lamp"
                )
            middle = score_sample(score, midpoint)
            pending[-1] = (b, interval_error(middle, b, contours))
            pending.append((middle, interval_error(a, middle, contours)))
            additions += 1
    return refined, worst, base_worst


def compile_scene(score: Score):
    for occluder in score.occluders:
        # Between joint depth knots, each ordering difference is affine.
        # With the denominator positive, the magnification test is affine too.
        for t in sorted(authored_times(score, occluder)):
            pose_at(score, occluder, t)
    regular = (round(i / score.fps, 9) for i in range(math.ceil(score.duration * score.fps)))
    base_times = sorted(authored_times(score) | set(score.frames) | set(regular))
    base = [score_sample(score, t) for t in base_times]
    samples, worst, base_worst = refine(score, base)
    times = tuple(entry.time for entry in samples)
    poses = tuple(tuple(entry.pose for entry in projections)
                  for projections in zip(*(sample.projections for sample in samples)))
    return Scene(score, times, poses, worst, base_worst, len(base))
