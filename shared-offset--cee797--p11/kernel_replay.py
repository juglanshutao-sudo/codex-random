"""POSIX reference runner. One real process services each logical fd table."""

import errno
import os
import tempfile
from multiprocessing import Pipe
from pathlib import Path



def measure_offset_domain(path):
    """Bracket the largest accepted nonnegative absolute offset on this filesystem."""
    largest_signed = (1 << 63) - 1
    fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_RDONLY, 0o600)
    calls = 0

    def seek(position):
        nonlocal calls
        calls += 1
        try:
            os.lseek(fd, position, os.SEEK_SET)
        except OSError as exc:
            if exc.errno not in (errno.EINVAL, errno.EOVERFLOW, errno.EFBIG):
                raise
            return errno.errorcode[exc.errno]
        return None

    try:
        error = seek(largest_signed)
        if error is None:
            return {"basis": "scratch-filesystem", "maximum": largest_signed,
                    "overflow_error": "EOVERFLOW", "first_rejected": None, "probe_calls": calls}
        low, high = 0, largest_signed
        while high - low > 1:
            mid = (low + high) // 2
            rejected = seek(mid)
            if rejected is None:
                low = mid
            else:
                high, error = mid, rejected
        return {"basis": "scratch-filesystem", "maximum": low, "overflow_error": error,
                "first_rejected": high, "probe_calls": calls}
    finally:
        os.close(fd)
        path.unlink()


def rpc(channel, command):
    channel.send(command)
    ok, reply = channel.recv()
    if not ok:
        raise RuntimeError(reply)
    return reply


def operate(step, slots, paths, missing):
    op = step["op"]
    fd = step["fd"]
    raw = slots.get(fd, -1)
    try:
        if op == "open":
            if fd in slots:
                return {"error": "SLOT_BUSY"}
            new = os.open(paths.get(step["path"], missing), os.O_RDONLY)
            slots[fd] = new
            os.set_inheritable(new, not step.get("cloexec", False))
        elif op == "dup":
            if raw < 0:
                os.dup(raw)  # Obtain the native errno before checking the logical destination.
            if step["to"] in slots:
                return {"error": "SLOT_BUSY"}
            new = os.dup(raw)
            slots[step["to"]] = new
            os.set_inheritable(new, True)
        elif op == "dup2":
            target = step["to"]
            destination = slots.get(target)
            # Reserve a new numeric target if this logical name is unused.
            reserved = destination is None and raw >= 0
            if reserved:
                destination = os.open(os.devnull, os.O_RDONLY)
            try:
                new = os.dup2(raw, -1 if destination is None else destination)
            except BaseException:
                if reserved:
                    os.close(destination)
                raise
            slots[target] = new
        elif op == "read":
            data = os.read(raw, step["count"])
            return {"hex": data.hex(), "offset": os.lseek(raw, 0, os.SEEK_CUR)}
        elif op == "seek":
            whence = {"SET": os.SEEK_SET, "CUR": os.SEEK_CUR, "END": os.SEEK_END}[step["whence"]]
            return {"offset": os.lseek(raw, step["offset"], whence)}
        elif op == "set_cloexec":
            os.set_inheritable(raw, not step["value"])
        elif op == "close":
            os.close(raw)
            del slots[fd]
        return {}
    except OSError as err:
        return {"error": errno.errorcode[err.errno]}


def spawn_worker(channel, slots, paths, missing, unused):
    try:
        pid = os.fork()
    except BaseException:
        channel.close()
        raise
    if pid:
        channel.close()
        return pid
    try:
        for conn in unused:
            conn.close()
        worker(channel, slots, paths, missing)
    except BaseException:
        os._exit(1)
    os._exit(0)


def worker(channel, slots, paths, missing):
    children = {}
    try:
        while True:
            try:
                command = channel.recv()
            except EOFError:
                break
            route, kind, data = command
            try:
                if route:
                    target = children[route[0]][1]
                    result = rpc(target, (route[1:], kind, data))
                elif kind == "stop":
                    channel.send((True, None))
                    break
                elif kind == "move":
                    fd, position = data
                    result = os.lseek(slots[fd], position, os.SEEK_SET)
                elif kind == "snapshot":
                    result = {fd: {"offset": os.lseek(raw, 0, os.SEEK_CUR),
                                   "cloexec": not os.get_inheritable(raw)} for fd, raw in slots.items()}
                elif data["op"] == "fork":
                    owner, peer = Pipe()
                    unused = [channel, owner] + [c for _, c in children.values()]
                    try:
                        pid = spawn_worker(peer, slots, paths, missing, unused)
                    except BaseException:
                        owner.close()
                        raise
                    children[data["child"]] = (pid, owner)
                    result = {}
                else:
                    result = operate(data, slots, paths, missing)
                channel.send((True, result))
            except Exception as exc:
                channel.send((False, f"{type(exc).__name__}: {exc}"))
    finally:
        for pid, conn in children.values():
            conn.close()  # EOF causes orderly recursive termination.
            os.waitpid(pid, 0)
        for raw in slots.values():
            os.close(raw)
        channel.close()


class Kernel:
    def __init__(self, files):
        if not hasattr(os, "fork"):
            raise RuntimeError("--kernel requires POSIX fork")
        self.files = files
        self.routes = {"parent": []}

    def __enter__(self):
        self.scratch = tempfile.TemporaryDirectory(prefix="shared-offset-")
        try:
            root = Path(self.scratch.name)
            self.domain = measure_offset_domain(root / "offset-domain-probe")
            paths = {}
            for index, (path, content) in enumerate(self.files.items()):
                local = root / str(index)
                local.write_bytes(content)
                paths[path] = local
            self.channel, remote = Pipe()
            try:
                self.pid = spawn_worker(remote, {}, paths, root / "unallocated", [self.channel])
            except BaseException:
                self.channel.close()
                raise
            return self
        except BaseException:
            self.scratch.cleanup()
            raise

    def __exit__(self, typ, val, tb):
        self.channel.close()
        try:
            _, status = os.waitpid(self.pid, 0)
            if typ is None and os.waitstatus_to_exitcode(status) != 0:
                raise RuntimeError("kernel worker exited unsuccessfully")
        finally:
            self.scratch.cleanup()

    def apply(self, step):
        route = self.routes[step["p"]]
        result = rpc(self.channel, (route, "action", step))
        if step["op"] == "fork":
            self.routes[step["child"]] = route + [step["child"]]
        return result

    def snapshot(self):
        return {p: rpc(self.channel, (route, "snapshot", None)) for p, route in self.routes.items()}

    def probe_aliases(self, before):
        """Identify cursor-sharing classes without consulting the model or operation history."""
        slots = sorted((p, fd) for p, entries in before.items() for fd in entries)
        remaining = set(slots)
        groups, experiments = [], []
        for source in slots:
            if source not in remaining:
                continue
            p, fd = source
            original = before[p][fd]["offset"]
            marker = 1 if original == 0 else 0
            if marker > self.domain["maximum"]:
                raise RuntimeError("filesystem cannot represent a distinct probe offset")
            route = self.routes[p]
            try:
                rpc(self.channel, (route, "move", (fd, marker)))
                during = self.snapshot()
            finally:
                rpc(self.channel, (route, "move", (fd, original)))
            restored = self.snapshot()
            if restored != before:
                raise RuntimeError(f"offset probe failed to restore the fd tables at {source!r}")
            changed, observations = [], []
            for proc, name in slots:
                previous = before[proc][name]["offset"]
                observed = during[proc][name]["offset"]
                if observed != previous:
                    changed.append((proc, name))
                    if previous != original or observed != marker:
                        raise RuntimeError("a probe revealed an unrelated cursor movement")
                observations.append({"slot": [proc, name], "before": previous, "during": observed,
                                     "restored": restored[proc][name]["offset"]})
            if source not in changed or not remaining.issuperset(changed):
                raise RuntimeError("offset probes did not form disjoint sharing groups")
            remaining.difference_update(changed)
            groups.append([list(slot) for slot in changed])
            experiments.append({"source": list(source), "marker": marker, "observations": observations})
        return {"groups": groups, "experiments": experiments}
