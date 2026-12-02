"""Compare the release to two complete independent-process reprints in a temp directory."""
import argparse
import hashlib
import json
from pathlib import Path
import platform
import subprocess
import sys
import tempfile
import numpy
import PIL

ROOT=Path(__file__).resolve().parent
FILM=ROOT/"film/salt-in-the-teeth.mp4"

def fingerprints(path):
    stream=subprocess.check_output(["ffmpeg","-v","error","-threads","1","-i",str(path),
        "-map","0:v:0","-pix_fmt","rgb24","-threads","1","-c:v","rawvideo",
        "-f","hash","-hash","sha256","-"],text=True)
    count=int(subprocess.check_output(["ffprobe","-v","error","-count_frames","-select_streams","v:0",
        "-show_entries","stream=nb_read_frames","-of","csv=p=0",str(path)],text=True).strip())
    return {"decoded_frames":count,"container_sha256":hashlib.sha256(path.read_bytes()).hexdigest(),
        "full_decoded_rgb24_sha256":stream.strip().split("=")[-1].lower()}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--film",type=Path,default=FILM)
    args=parser.parse_args()
    prints={"release":fingerprints(args.film)}
    with tempfile.TemporaryDirectory() as temp:
        for n in [1,2]:
            path=Path(temp)/f"reprint-{n}.mp4"
            subprocess.run([sys.executable,str(ROOT/"make.py"),"render","--film",str(path)],check=True)
            prints[f"reprint_{n}"]=fingerprints(path)
    report={"environment":{"machine":platform.machine(),"python":sys.version.split()[0],
        "numpy":numpy.__version__,"pillow":PIL.__version__,
        "ffmpeg":subprocess.check_output(["ffmpeg","-version"],text=True).splitlines()[0]},
        "output_threads":1,"fingerprints":prints}
    print(json.dumps(report,indent=2))
    if prints["release"]["decoded_frames"]!=648 or any(value!=prints["release"] for value in prints.values()):
        raise SystemExit("A local reprint differs. Compare the container and full decoded RGB digests separately.")

if __name__=="__main__":
    main()
