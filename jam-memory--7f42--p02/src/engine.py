"""Compile project-local C99 to a temporary shared library for this invocation."""
import ctypes as ct
import os
from pathlib import Path
import shlex
import subprocess
import tempfile

import numpy as np


class Ring:
    def __init__(self):
        self._build = tempfile.TemporaryDirectory(prefix="jam-memory-")
        library = Path(self._build.name) / "ring.so"
        subprocess.run([*shlex.split(os.environ.get("CC", "cc")), "-O3", "-std=c99",
                        "-shared", "-fPIC", str(Path(__file__).with_name("ring.c")),
                        "-o", str(library)], check=True)
        self.simulate = ct.CDLL(str(library)).simulate
        self.simulate.argtypes = [ct.c_int] * 4 + [ct.c_uint64, ct.c_double, ct.c_double,
                                                    ct.c_int, ct.c_void_p, ct.c_void_p]
        self.simulate.restype = ct.c_int

    def run(self, length, cars, vmax, steps, seed, moving_p, stopped_p, clustered, trace=False):
        if not (1 <= cars <= length <= 1_000_000 and 0 <= vmax <= 254 and
                1 <= steps <= 1_000_000 and 0 <= seed < 2**64 and
                0 <= moving_p <= 1 and 0 <= stopped_p <= 1):
            raise ValueError("invalid simulation parameters")
        distances = np.empty(steps, dtype=np.int64)
        raster = np.zeros((steps, length), dtype=np.uint8) if trace else None
        rc = self.simulate(length, cars, vmax, steps, seed, moving_p, stopped_p,
                           clustered, distances.ctypes.data, raster.ctypes.data if trace else None)
        if rc:
            raise RuntimeError(f"ring integrator failed with status {rc}")
        return distances, raster
