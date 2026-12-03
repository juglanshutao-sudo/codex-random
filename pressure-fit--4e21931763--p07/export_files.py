"""Publish the validated report files on a POSIX filesystem under a directory lock."""
import fcntl
import json
import os
from pathlib import Path
import re
import stat
import sys
import tempfile

RESIDUAL = re.compile(r"residuals-[1-9][0-9]*\.csv\Z")
JOURNAL = ".pressure-fit-export-v1"

def managed(name):
    return name in ("workspace.json", "summary.json") or bool(RESIDUAL.fullmatch(name))

def restore(directory, journal):
    """The backups are immutable; restoring twice has the same result."""
    plan = json.loads((journal / "plan.json").read_text())
    if plan.get("format") != "pressure-fit-undo/1" or not isinstance(plan["old"], dict):
        raise ValueError("归算事务记录格式不符")
    for name, existed in plan["old"].items():
        if not managed(name) or not isinstance(existed, bool):
            raise ValueError("归算事务记录含未知文件")
        target = directory / name
        if existed:
            scratch = journal / "recovery"
            scratch.unlink(missing_ok=True)
            os.link(journal / "old" / name, scratch)
            os.replace(scratch, target)
        else:
            target.unlink(missing_ok=True)

def retire(journal):
    # A kill during recursive cleanup cannot leave a partly deleted live journal.
    with tempfile.TemporaryDirectory(prefix=".pressure-fit-done-", dir=journal.parent) as temp:
        os.rename(journal, Path(temp) / "finished")

def publish(directory, new):
    if not all(managed(name) and isinstance(text, str) for name,text in new.items()):
        raise ValueError("归算输出名称或内容无效")
    directory.mkdir(parents=True, exist_ok=True)
    descriptor = os.open(directory, os.O_RDONLY | os.O_DIRECTORY)
    try:
        fcntl.flock(descriptor, fcntl.LOCK_EX)
        journal = directory / JOURNAL
        if journal.exists() or journal.is_symlink():
            if journal.is_symlink() or not (journal / "plan.json").is_file():
                raise ValueError("事务路径已被其他文件占用")
            restore(directory, journal)
            retire(journal)
        names = sorted(set(new) | {p.name for p in directory.iterdir() if RESIDUAL.fullmatch(p.name)})
        old = {}
        for name in names:
            target = directory / name
            try:
                mode = target.lstat().st_mode
            except FileNotFoundError:
                old[name] = False
                continue
            if not stat.S_ISREG(mode):
                raise ValueError(f"输出位置 {name} 需要普通文件，原有场册保持完整")
            old[name] = True
        with tempfile.TemporaryDirectory(prefix=".pressure-fit-stage-", dir=directory) as temp:
            stage = Path(temp) / "transaction"
            (stage / "next").mkdir(parents=True)
            (stage / "old").mkdir()
            for name, existed in old.items():
                if existed:
                    os.link(directory / name, stage / "old" / name)
            for name, text in new.items():
                (stage / "next" / name).write_text(text,encoding="utf-8")
            (stage / "plan.json").write_text(json.dumps({"format":"pressure-fit-undo/1","old":old}))
            os.rename(stage, journal)
        try:
            for name in names:
                if name in new:
                    os.replace(journal / "next" / name, directory / name)
                else:
                    (directory / name).unlink()
        except BaseException:
            restore(directory, journal)
            retire(journal)
            raise
        retire(journal)
    finally:
        os.close(descriptor)

if __name__ == "__main__":
    try:
        publish(Path(sys.argv[1]), json.load(sys.stdin))
    except (OSError, ValueError, KeyError) as error:
        sys.exit(str(error))
