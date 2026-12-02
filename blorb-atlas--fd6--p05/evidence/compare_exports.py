"""Compare native exports against upstream blorbtool and decode their media metadata."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory


def run(command, cwd):
    return subprocess.check_output(command, cwd=cwd, text=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--blorbtool", required=True, type=Path, help="upstream blorbtool.py")
    args = parser.parse_args()
    upstream = args.blorbtool.resolve()
    main = Path(__file__).resolve().parents[1]
    story = main / "examples/tide-bell.zblorb"
    checks = []
    with TemporaryDirectory() as folder:
        directory = Path(folder)
        for usage, number, name in [("Exec", 0, "story.z5"), ("Pict", 7, "cover.png"),
                                    ("Snd", 3, "bell.aiff"), ("Data", 1, "register.txt")]:
            tool = [sys.executable, str(upstream), str(story), "export", usage, str(number), "ref-" + name]
            run(tool, directory)
            cmd = [sys.executable, str(main / "atlas.py"), str(story), "--lookup", usage,
                   str(number), "--export", name, "--json"]
            receipt = json.loads(run(cmd, directory))["export"]
            target = directory / name
            assert target.read_bytes() == (directory / ("ref-" + name)).read_bytes()
            checks.append(dict(usage=usage, number=number, comparison="identical", **receipt))
        for index in (1, 2):
            file = checks[index]["path"]
            cmd = ["ffprobe", "-v", "error", "-show_entries",
                   "stream=codec_name,sample_rate,channels,width,height,duration", "-of", "json", file]
            checks[index]["decoder"] = json.loads(run(cmd, directory))["streams"][0]
    print(json.dumps(dict(blorbtool_sha256=hashlib.sha256(upstream.read_bytes()).hexdigest(),
                          source_sha256=hashlib.sha256(story.read_bytes()).hexdigest(), results=checks), indent=2))
