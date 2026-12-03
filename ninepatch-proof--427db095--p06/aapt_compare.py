"""Optional single-density geometry cross-check against a locally supplied AAPT2."""
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile

PNG = b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR"


def read_compiled_geometry(flat):
    """Inspect the npTc PNG chunk embedded in a single compiled resource."""
    start = flat.find(PNG)
    if start == -1:
        raise ValueError("compiled resource has no embedded PNG")
    index = start + 8
    while index + 12 <= len(flat):
        length, kind = struct.unpack_from(">I4s", flat, index)
        data = flat[index+8:index+8+length]
        if len(data) != length or index+12+length > len(flat):
            raise ValueError("truncated compiled PNG chunk")
        if kind == b"npTc":
            if len(data) < 32:
                raise ValueError("short npTc header")
            _, nx, ny, colors = data[:4]
            if nx % 2 or ny % 2 or len(data) != 32 + 4*(nx + ny + colors):
                raise ValueError("invalid npTc region array lengths")
            left, right, top, bottom = struct.unpack_from(">4i", data, 12)
            cuts = struct.unpack_from(f">{nx+ny}i", data, 32)
            return {"stretch_x": [list(cuts[i:i+2]) for i in range(0, nx, 2)],
                    "stretch_y": [list(cuts[i:i+2]) for i in range(nx, nx+ny, 2)],
                    "padding_ltrb": [left, top, right, bottom], "region_count": colors}
        if kind == b"IEND":
            break
        index += length + 12
    raise ValueError("compiled PNG is missing its npTc geometry chunk")


def compare(binary, source, expected):
    executable = shutil.which(str(binary))
    if executable is None:
        raise ValueError(f"AAPT2 executable not found: {binary}")
    executable = str(Path(executable).resolve())
    with tempfile.TemporaryDirectory(prefix="nineproof-compiler-") as tmp:
        work = Path(tmp)
        stage = work / "drawable-mdpi" / "probe.9.png"
        stage.parent.mkdir()
        shutil.copyfile(source, stage)
        (work / "out").mkdir()

        def call(*args):
            try:
                run = subprocess.run([executable, *args], cwd=work, capture_output=True,
                                     text=True, errors="replace", timeout=60)
            except subprocess.TimeoutExpired as exc:
                raise ValueError("AAPT2 did not finish within 60 seconds") from exc
            if run.returncode:
                message = (run.stderr or run.stdout).strip()
                raise ValueError(f"AAPT2 {args[0]} failed ({run.returncode}): {message}")
            return (run.stdout or run.stderr).strip()

        version = call("version")
        call("compile", "-o", "out", "drawable-mdpi/probe.9.png")
        candidates = list((work/"out").glob("*.flat"))
        if len(candidates) != 1:
            raise ValueError(f"AAPT2 produced {len(candidates)} flat files for one input")
        compiled = read_compiled_geometry(candidates[0].read_bytes())
    for key, actual in compiled.items():
        if expected[key] != actual:
            raise ValueError(f"AAPT2 geometry mismatch for {key}: proof {expected[key]}, compiler {actual}")
    return {"version": version, "checked": "compiled mdpi npTc geometry",
            "geometry": compiled, "matched": True}
