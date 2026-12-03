#!/usr/bin/env python3
"""Create a small reproducible release history in a fresh directory."""
import argparse
import os
from pathlib import Path
import subprocess
import sys

AUTHORS = [
    ("Rin L.", "rin@laptop.invalid"), ("Mira", "desk@example.org"),
    ("Rin L.", "rin@laptop.invalid"), ("Sol", "desk@example.org"),
    ("Rin (work)", "rin@office.invalid"), ("Casey", "casey@example.org"),
    ("Mira", "desk@example.org"),
]


def make_repo(path):
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1",
               GIT_COMMITTER_NAME="Example Maintainer", GIT_COMMITTER_EMAIL="maint@example.org",
               LC_ALL="C")
    path.mkdir()  # Refuse to add fixture commits to an existing directory.
    def git(*args):
        return subprocess.check_output(["git", "-C", str(path), *args], env=env)

    git("init", "-q", "--template=", "-b", "main", "--object-format=sha1")
    for index, (name, email) in enumerate(AUTHORS, 1):
        stamp = f"2020-01-{index:02}T12:00:00+00:00"
        env.update(GIT_AUTHOR_NAME=name, GIT_AUTHOR_EMAIL=email, GIT_AUTHOR_DATE=stamp,
                   GIT_COMMITTER_DATE=stamp)
        git("commit", "-q", "--allow-empty", "-m", f"Work item {index}")
        if index == 3:
            git("tag", "r1")
    git("tag", "r2")
    return git("rev-parse", "HEAD").decode().strip()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="在一个新目录中创建 7 枚真实 Git 提交及两个标签")
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    try:
        print(make_repo(args.directory))
    except (OSError, subprocess.CalledProcessError) as exc:
        print(f"make_repo: {exc}", file=sys.stderr)
        sys.exit(2)
