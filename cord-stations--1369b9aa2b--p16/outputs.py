"""同目录预写、提交与普通 I/O 故障回滚。"""
import hashlib
import os
from pathlib import Path
from shutil import copy2, copymode
from tempfile import NamedTemporaryFile


def distinct(source, paths):
    resolved = []
    for path in [source, *paths]:
        try:
            target = Path(path).resolve()
        except RuntimeError as exc:
            raise ValueError(f"路径形成符号链接循环：{path}") from exc
        if any(target == prior or (
            target.exists() and prior.exists() and target.samefile(prior)
        ) for prior in resolved):
            raise ValueError(f"输入和各输出必须对应不同文件：{path}")
        if target.exists() and not target.is_file():
            raise ValueError(f"目标必须是普通文件：{path}")
        resolved.append(target)
    return resolved[1:]


def temporary(target):
    return NamedTemporaryFile(dir=target.parent,prefix=".cord-stage-",delete=False)


def publish(source, items):
    """items 是有序的 (路径, 内容) 对。普通提交错误触发逆序恢复。"""
    paths = distinct(source,[path for path,_ in items])
    locks = []
    staged = {}
    backups = {}
    committed = []
    retained = set()
    try:
        # 使用同一路径的其他 Cord 进程要么完整提交，要么先收到忙碌错误。
        for target in sorted(paths):
            key = hashlib.sha256(os.fsencode(os.path.normcase(target))).hexdigest()
            lock = target.parent/(".cord-lock-"+key)
            try:
                lock.mkdir(mode=0o700)
            except FileExistsError as exc:
                raise OSError(f"输出忙碌，锁目录为 {lock}") from exc
            locks.append(lock)
        for target,(_,body) in zip(paths,items):
            with temporary(target) as tmp:
                staged[target] = Path(tmp.name)
                tmp.write(body.encode("utf8"))
            if target.exists():
                with temporary(target) as backup:
                    backups[target] = Path(backup.name)
                copy2(target,backups[target])
                copymode(target,staged[target])
        for target in paths:
            os.replace(staged[target],target)
            committed.append(target)
    except OSError as exc:
        failures = []
        for target in reversed(committed):
            try:
                if target in backups:
                    os.replace(backups[target],target)
                else:
                    target.unlink()
            except OSError as rollback:
                backup = backups.get(target)
                if backup:
                    retained.add(backup)
                failures.append(f"{target}：{rollback}；备份={backup}")
        if failures:
            raise OSError("回滚需人工恢复："+" / ".join(failures)) from exc
        raise
    finally:
        for tmp in [*staged.values(),*backups.values()]:
            if tmp not in retained:
                tmp.unlink(missing_ok=True)
        for lock in reversed(locks):
            lock.rmdir()
