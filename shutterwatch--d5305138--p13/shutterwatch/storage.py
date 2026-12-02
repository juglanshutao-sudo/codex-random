"""Checksummed, atomic JSON; loading reexecutes the ledger and checks public frames."""
from copy import deepcopy
import hashlib
import json
import os
from pathlib import Path
import tempfile

from . import RULES_VERSION, __version__
from .content import CONTENT_HASH
from .engine import Session, canonical

MAX_BYTES = 32*1024*1024
MAX_ACTIONS = 12000


class StorageError(ValueError):
    pass


def _envelope(payload):
    return {"payload": payload, "sha256": hashlib.sha256(canonical(payload).encode()).hexdigest()}


def atomic_json(path, payload, backup=False):
    path = Path(path).expanduser()
    path.parent.mkdir(parents=True, exist_ok=True)
    data = (json.dumps(_envelope(payload), ensure_ascii=False, sort_keys=True, indent=2)+"\n").encode()
    if len(data) > MAX_BYTES:
        raise StorageError("保存超过 32 MiB 上限。")
    fd, temporary = tempfile.mkstemp(prefix=path.name+".", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as file:
            file.write(data)
            file.flush()
            os.fsync(file.fileno())
        if backup and path.exists():
            try:
                read_payload(path)
            except StorageError:
                pass  # A damaged current file must not replace a valid previous backup.
            else:
                previous = path.read_bytes()
                backup_path = path.with_suffix(path.suffix+".bak")
                backup_fd, backup_temp = tempfile.mkstemp(prefix=backup_path.name+".", suffix=".tmp", dir=path.parent)
                try:
                    with os.fdopen(backup_fd, "wb") as file:
                        file.write(previous)
                        file.flush()
                        os.fsync(file.fileno())
                    os.replace(backup_temp, backup_path)
                finally:
                    if os.path.exists(backup_temp):
                        os.unlink(backup_temp)
        os.replace(temporary, path)
        try:
            directory = os.open(path.parent, os.O_RDONLY)
            try:
                os.fsync(directory)
            finally:
                os.close(directory)
        except OSError:
            pass
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def read_envelope(path):
    """Integrity only, for explicit safe dispatch between frozen rule engines."""
    path = Path(path).expanduser()
    try:
        if path.stat().st_size > MAX_BYTES:
            raise StorageError("文件超过 32 MiB 上限。")
        envelope = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        raise StorageError(f"无法读取保存文件：{error}") from error
    if not isinstance(envelope, dict) or set(envelope) != {"payload", "sha256"}:
        raise StorageError("不是有效的 Shutterwatch 完整性封装。")
    payload = envelope["payload"]
    if hashlib.sha256(canonical(payload).encode()).hexdigest() != envelope["sha256"]:
        raise StorageError("完整性校验失败；可尝试同名 .bak 备份。")
    if not isinstance(payload, dict):
        raise StorageError("保存 payload 必须是对象。")
    return payload


def require_current(payload):
    if payload.get("rules") == 1:
        raise StorageError("这是规则 1 的历史文件。继续旧存档请用 python3 -m shutterwatch.legacy_v1 --save 原路径；"
                           "旧回放可直接用 python3 -m shutterwatch replay 路径。当前会话未改变。")
    if payload.get("rules") != RULES_VERSION or payload.get("content") != CONTENT_HASH:
        raise StorageError("规则或关卡版本不匹配；请使用创建文件时的冻结版本。")


def read_payload(path):
    payload = read_envelope(path)
    require_current(payload)
    return payload


def replay_payload(session):
    return dict(format="shutterwatch-replay", rules=RULES_VERSION, version=__version__, content=CONTENT_HASH,
                config=deepcopy(session.config), actions=deepcopy(session.history), final_digest=session.digest())


def save(session, path):
    payload = replay_payload(session)
    payload["format"] = "shutterwatch-save"
    payload["state"] = session.state_dict()
    atomic_json(path, payload, backup=True)


def export(session, path):
    atomic_json(path, replay_payload(session))


def verify_payload(payload, collect_frames=False):
    require_current(payload)
    if payload.get("format") not in ("shutterwatch-save", "shutterwatch-replay"):
        raise StorageError("未知保存格式。")
    config, actions = payload.get("config"), payload.get("actions")
    if not isinstance(config, dict) or set(config) != {"seed", "practice"}:
        raise StorageError("配置结构无效。")
    if not isinstance(actions, list) or len(actions) > MAX_ACTIONS:
        raise StorageError("动作账本无效或超过 12000 项。")
    try:
        session = Session(**config)
    except ValueError as error:
        raise StorageError(f"配置无效：{error}") from error
    frames = [session.state_dict()] if collect_frames else []
    for index, event in enumerate(actions, 1):
        if not isinstance(event, dict) or not isinstance(event.get("command"), str) or len(event["command"]) > 120:
            raise StorageError(f"动作 {index} 格式无效。")
        reply = session.command(event["command"])
        if not reply.ok or not reply.recorded:
            raise StorageError(f"动作 {index} 无法重新执行：{reply.text}")
        if session.digest() != event.get("digest"):
            raise StorageError(f"动作 {index} 状态不一致。")
        if session.public_summary() != event.get("public"):
            raise StorageError(f"动作 {index} 可见地图或公开状态不一致。")
        if collect_frames:
            frames.append(session.state_dict())
    if session.digest() != payload.get("final_digest"):
        raise StorageError("最终状态不一致。")
    if payload["format"] == "shutterwatch-save" and session.state_dict() != payload.get("state"):
        raise StorageError("保存快照与动作重执行不一致。")
    return session, frames


def load(path):
    payload = read_payload(path)
    if payload.get("format") != "shutterwatch-save":
        raise StorageError("这不是存档；回放请使用 replay 子命令。")
    return verify_payload(payload)[0]


def verify(path, collect_frames=False):
    return verify_payload(read_payload(path), collect_frames)
