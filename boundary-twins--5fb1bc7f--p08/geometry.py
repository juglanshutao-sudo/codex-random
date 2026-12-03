"""Local 3D frames in metres and GEOS planar overlay. No Python package dependencies."""
import ctypes as C
import ctypes.util
import math
from contextlib import contextmanager
from dataclasses import dataclass


def sub(a, b):
    return tuple(x-y for x, y in zip(a, b))


def dot(a, b):
    return sum(x*y for x, y in zip(a, b))


def cross(a, b):
    return (a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0])


def unit(a):
    length = math.hypot(*a)
    if length < 1e-15 or not math.isfinite(length):
        raise ValueError("零面积或无法定义法线")
    return tuple(x/length for x in a)


@dataclass
class Face:
    points: list
    origin: tuple
    normal: tuple
    u: tuple
    v: tuple

    @classmethod
    def make(cls, points, tolerance):
        if len(points) > 1 and points[0] == points[-1]:
            points = points[:-1]
        if len(set(points)) < 3 or len(set(points)) != len(points):
            raise ValueError("顶点不足或环内存在重复顶点")
        origin = points[0]
        vectors = [sub(p, origin) for p in points]
        normals = [cross(a, b) for a, b in zip(vectors, vectors[1:])]
        normal = unit(tuple(math.fsum(c[i] for c in normals) for i in range(3)))
        if any(abs(dot(p, normal)) > tolerance for p in vectors):
            raise ValueError("多边形超过共面容差")
        axis = min(((1,0,0), (0,1,0), (0,0,1)), key=lambda a: abs(dot(a, normal)))
        u = unit(cross(axis, normal))
        return cls(points, origin, normal, u, cross(normal, u))

    def project(self, points):
        vectors = [sub(p, self.origin) for p in points]
        return [(dot(p, self.u), dot(p, self.v)) for p in vectors]

    def coplanar(self, other, tolerance, angle):
        cosine = min(1.0, abs(dot(self.normal, other.normal)))
        if cosine + 1e-14 < math.cos(math.radians(angle)):
            return False
        return all(abs(dot(sub(p, self.origin), self.normal)) <= tolerance for p in other.points) and all(
            abs(dot(sub(p, other.origin), other.normal)) <= tolerance for p in self.points)


class Overlay:
    """A short-lived pool owns every GEOS geometry created for one Surface."""
    def __init__(self):
        library = C.util.find_library("geos_c")
        if library is None:
            raise RuntimeError("需要 GEOS C 共享库（Debian/Ubuntu 可安装 libgeos-c1v5）")
        self.lib = C.CDLL(library)
        ptr, dbl, ch = C.c_void_p, C.c_double, C.c_char
        functions = {
            "GEOS_init_r": (ptr, []), "GEOS_finish_r": (None, [ptr]),
            "GEOSGeomFromWKT_r": (ptr, [ptr, C.c_char_p]),
            "GEOSisValid_r": (ch, [ptr, ptr]), "GEOSArea_r": (C.c_int, [ptr, ptr, C.POINTER(dbl)]),
            "GEOSIntersection_r": (ptr, [ptr, ptr, ptr]), "GEOSUnion_r": (ptr, [ptr, ptr, ptr]),
            "GEOSGeom_destroy_r": (None, [ptr, ptr]),
        }
        for name, (result, args) in functions.items():
            fn = getattr(self.lib, name)
            fn.restype, fn.argtypes = result, args
        self.ctx = self.lib.GEOS_init_r()
        if not self.ctx:
            raise RuntimeError("GEOS 无法初始化")
        self.pool = []

    @contextmanager
    def scope(self):
        start = len(self.pool)
        try:
            yield
        finally:
            for ptr in self.pool[start:]:
                self.lib.GEOSGeom_destroy_r(self.ctx, ptr)
            del self.pool[start:]

    def close(self):
        self.lib.GEOS_finish_r(self.ctx)

    def keep(self, ptr):
        if not ptr:
            raise ValueError("GEOS 多边形布尔运算失败")
        self.pool.append(ptr)
        return ptr

    def polygon(self, ring):
        coords = ", ".join(f"{x:.17g} {y:.17g}" for x, y in [*ring, ring[0]])
        geom = self.keep(self.lib.GEOSGeomFromWKT_r(self.ctx, f"POLYGON (({coords}))".encode()))
        if self.lib.GEOSisValid_r(self.ctx, geom) != b"\x01":
            raise ValueError("GEOS 检出自交或无效环")
        return geom

    def intersect(self, left, right):
        return self.keep(self.lib.GEOSIntersection_r(self.ctx, left, right))

    def union(self, left, right):
        return right if left is None else self.keep(self.lib.GEOSUnion_r(self.ctx, left, right))

    def area(self, geom):
        area = C.c_double()
        if not self.lib.GEOSArea_r(self.ctx, geom, C.byref(area)):
            raise ValueError("GEOS 无法求面积")
        return area.value
