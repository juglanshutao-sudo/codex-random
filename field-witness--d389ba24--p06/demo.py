"""Generate original video fixtures and an end-to-end report in a new directory."""
import argparse
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent


def run(*args):
    subprocess.run([str(x) for x in args], check=True)


def generate(out):
    out.mkdir()
    pressure = "nullsrc=s=160x120:r=25:d=2,geq=lum='128+65*sin(.06*X+.04*Y+.4*N)+30*cos(.04*X-.06*Y-.8*N)':cb=128:cr=128"
    for name, generator, transform in [
        ("top", "testsrc2=s=320x240:r=50:d=2", "tinterlace=interleave_top"),
        ("bottom", "testsrc2=s=320x240:r=50:d=2", "tinterlace=interleave_bottom"),
        ("smooth", pressure, "setfield=prog"),
        ("still", "color=gray:s=160x120:r=25:d=2", "setfield=prog")
    ]:
        run("ffmpeg", "-v", "error", "-nostdin", "-f", "lavfi", "-i", generator, "-vf",
            transform, "-threads", "1", "-f", "yuv4mpegpipe", out / (name + ".y4m"))
    run("ffmpeg", "-v", "error", "-i", out / "top.y4m", "-i", out / "bottom.y4m", "-filter_complex",
        "[0:v][1:v]concat=n=2:v=1:a=0,setfield=prog", "-threads", "1", "-c:v", "ffv1",
        "-fflags", "+bitexact", out / "splice.mkv")
    run(sys.executable, HERE / "witness.py", "scan", *sorted(out.glob("*.y4m")), out / "splice.mkv",
        "--window", "1", "-o", out / "report.json")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("new_directory", type=Path)
    generate(parser.parse_args().new_directory)
