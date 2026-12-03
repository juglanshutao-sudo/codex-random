"""Package the sixteen projects and their evidence from a committed Git revision."""
import argparse
from html import escape
from pathlib import Path
import subprocess
import tarfile
from zipfile import ZIP_DEFLATED, ZipFile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
REL = HERE.relative_to(ROOT).as_posix()


def git(*args):
    return subprocess.check_output(["git", "-C", str(ROOT), *args], text=True).strip()


def build(path, revision):
    commit = git("rev-parse", "--verify", revision + "^{commit}")
    roots = git("ls-tree", "-d", "--name-only", commit).splitlines()
    projects = sorted(p for p in roots if "--7ab368--p" in p)
    if len(projects) != 16:
        raise ValueError(f"Expected sixteen projects in {commit}, found {len(projects)}")
    with path.open("xb") as stream:
        try:
            with ZipFile(stream, "w", compression=ZIP_DEFLATED) as output:
                for project in [*projects, REL]:
                    tree = git("rev-parse", commit + ":" + project)
                    with subprocess.Popen(["git", "-C", str(ROOT), "archive", tree], stdout=subprocess.PIPE) as archive:
                        with tarfile.open(fileobj=archive.stdout, mode="r|") as tar:
                            for entry in tar:
                                if entry.isfile():
                                    output.writestr(project + "/" + entry.name, tar.extractfile(entry).read())
                        archive.stdout.close()
                        if archive.wait():
                            raise RuntimeError(f"git archive failed: {project}")
                home = "./" + REL + "/showcase/index.html"
                output.writestr("index.html", '<!doctype html><meta charset="utf-8"><meta http-equiv="refresh" content="0;url='+escape(home)+'"><a href="'+escape(home)+'">打开作品展</a>')
                output.writestr("START-HERE.txt", "解压后在本目录运行 python3 -m http.server 8000 --bind 127.0.0.1，然后在浏览器打开 http://127.0.0.1:8000/ 。\n实验、命令行与素材支持分别见各项目 README.md。\n来源提交 "+commit+"\n")
        except BaseException:
            path.unlink(missing_ok=True)
            raise
    print(f"{len(projects)} projects, {path.stat().st_size:,} bytes, source {commit}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="new ZIP path")
    parser.add_argument("--revision", default="HEAD", help="source revision in this repository")
    args = parser.parse_args()
    build(args.output, args.revision)
