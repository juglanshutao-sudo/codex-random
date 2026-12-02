"""Project flat occluder geometry onto a parallel receiver."""
from bisect import bisect_right
from dataclasses import dataclass
import math

from score import Key, Occluder, Score, ScoreError


MAX_MAGNIFICATION = 64


@dataclass(frozen=True)
class Pose:
    x: float
    y: float
    scale: float
    angle: float


@dataclass(frozen=True)
class Scene:
    score: Score
    times: tuple[float, ...]
    poses: tuple[tuple[Pose, ...], ...]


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


def pose_at(score: Score, occluder: Occluder, t: float):
    lx, ly, lz = sample(score.lamp, t).position
    blocker = sample(occluder.keys, t)
    bx, by, bz = blocker.position
    sz = score.screen.z
    where = f"occluder {occluder.name!r} at {t:g}s"
    if not lz < bz < sz:
        raise ScoreError(f"{where}: plane order requires lamp.z < object.z < screen.z "
                         f"(got {lz:g}, {bz:g}, {sz:g})")
    ratio = (sz - lz) / (bz - lz)
    if ratio > MAX_MAGNIFICATION:
        raise ScoreError(f"{where}: magnification {ratio:.4g} exceeds {MAX_MAGNIFICATION}; "
                         "move the occluder away from the lamp")
    return Pose(lx + ratio * (bx - lx), ly + ratio * (by - ly),
                ratio * blocker.scale, blocker.angle)


def authored_times(score, occluder=None):
    objects = score.occluders if occluder is None else (occluder,)
    return {key.t for keys in (score.lamp, *(obj.keys for obj in objects)) for key in keys}


def compile_scene(score: Score):
    for occluder in score.occluders:
        # Between joint depth knots, each ordering difference is affine.
        # With the denominator positive, the magnification test is affine too.
        for t in sorted(authored_times(score, occluder)):
            pose_at(score, occluder, t)
    regular = (round(i / score.fps, 9) for i in range(math.ceil(score.duration * score.fps)))
    times = tuple(sorted(authored_times(score) | set(score.frames) | set(regular)))
    poses = tuple(tuple(pose_at(score, obj, t) for t in times) for obj in score.occluders)
    return Scene(score, times, poses)
