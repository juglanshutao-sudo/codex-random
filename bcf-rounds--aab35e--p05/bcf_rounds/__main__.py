"""Command-line entry point; publish both reports as a single new directory."""
import argparse
import json
import os
import sys
import tempfile
from pathlib import Path

from .diff import compare
from .reader import load_package
from .report import markdown


def publish(directory, data):
    outputs = {
        "changes.json": json.dumps(data, ensure_ascii=False, indent=2) + "\n",
        "agenda.md": markdown(data),
    }
    if directory.exists():
        # Repeating the same command is safe and leaves existing reports intact.
        if directory.is_dir() and all(
            (directory / name).is_file() and (directory / name).read_bytes() == text.encode("utf-8")
            for name, text in outputs.items()
        ):
            return
        raise ValueError(f"output already exists: {directory}; choose a new report directory")
    directory.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=directory.parent, prefix=".bcf-rounds-") as temp:
        staged = Path(temp) / "report"
        staged.mkdir()
        for name, text in outputs.items():
            (staged / name).write_bytes(text.encode("utf-8"))
        os.rename(staged, directory)


def main(argv=None):
    parser = argparse.ArgumentParser(description="按 GUID 比较两轮 BCF-XML 3.0，生成中文会议议程。")
    parser.add_argument("old", type=Path, help="旧轮 BCF 文件")
    parser.add_argument("new", type=Path, help="新轮 BCF 文件")
    parser.add_argument("--owner", help="负责人全名或邮箱，匹配任一轮，忽略大小写")
    parser.add_argument("--out", type=Path, default=Path("bcf-agenda"), help="新建结果目录")
    args = parser.parse_args(argv)
    try:
        result = compare(load_package(args.old), load_package(args.new),
                         old_label=str(args.old), new_label=str(args.new), owner=args.owner)
        publish(args.out, result)
    except (OSError, ValueError) as error:
        print(f"bcf-rounds: {error}", file=sys.stderr)
        return 2
    print(f"{args.out}: {len(result['changes'])} changes, {len(result['findings'])} findings")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
