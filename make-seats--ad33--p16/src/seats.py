#!/usr/bin/env python3
"""POSIX GNU make jobserver client. Task input and machine output use JSON Lines."""
import argparse
from collections import Counter
import ctypes
import errno
import fcntl
import json
import os
from pathlib import Path
import re
import select
import signal
import stat
import subprocess
import sys
import time


def auth_from(flags):
    # MAKEFLAGS uses backslash escaping. Variable overrides follow a standalone --.
    auth = None
    for match in re.finditer(r"(?:\\.|[^\s\\])+", flags):
        word = re.sub(r"\\(.)", r"\1", match.group())
        if word == "--":
            break
        if word.startswith(("--jobserver-auth=", "--jobserver-fds=")):
            auth = word.partition("=")[2]
    return auth


class Jobserver:
    pass_fds = ()

    def watch(self):
        self.readable = select.poll()
        self.readable.register(self.read_fd, select.POLLIN)

    def give(self, token):
        if os.write(self.write_fd, token) != 1:
            raise OSError("short write returning jobserver token")

    def close(self):
        os.close(self.write_fd)
        os.close(self.read_fd)


class Fifo(Jobserver):
    kind = "fifo"

    def __init__(self, auth):
        if not auth.startswith("fifo:") or not auth[5:]:
            raise ValueError("expected GNU Make 4.4+ --jobserver-style=fifo")
        path = auth[5:]
        self.read_fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK)
        try:
            info = os.fstat(self.read_fd)
            if not stat.S_ISFIFO(info.st_mode):
                raise ValueError("jobserver path must be a FIFO")
            self.write_fd = os.open(path, os.O_WRONLY | os.O_NONBLOCK)
            if not os.path.samestat(info, os.fstat(self.write_fd)):
                os.close(self.write_fd)
                raise ValueError("jobserver path changed during open")
            self.watch()
        except BaseException:
            os.close(self.read_fd)
            raise

    def take(self):
        try:
            token = os.read(self.read_fd, 1)
        except BlockingIOError:
            return None
        if len(token) != 1:
            raise OSError("jobserver FIFO closed")
        return token


class InheritedPipe(Jobserver):
    kind = "pipe"

    def __init__(self, read_fd, write_fd):
        if not (2 < read_fd <= 2**31 - 1 and 2 < write_fd <= 2**31 - 1):
            raise ValueError("invalid inherited jobserver descriptors")
        rinfo, winfo = os.fstat(read_fd), os.fstat(write_fd)
        if not (stat.S_ISFIFO(rinfo.st_mode) and stat.S_ISFIFO(winfo.st_mode)):
            raise ValueError("jobserver descriptors must be pipe endpoints")
        # Linux exposes the same inode for both ends. POSIX need not expose it.
        if sys.platform.startswith("linux") and not os.path.samestat(rinfo, winfo):
            raise ValueError("jobserver descriptors must identify the same pipe")
        rmode = fcntl.fcntl(read_fd, fcntl.F_GETFL) & os.O_ACCMODE
        wmode = fcntl.fcntl(write_fd, fcntl.F_GETFL) & os.O_ACCMODE
        if rmode != os.O_RDONLY or wmode != os.O_WRONLY:
            raise ValueError("jobserver expects a read end followed by a write end")
        self.read_fd, self.write_fd = read_fd, write_fd
        self.pass_fds = (read_fd, write_fd)
        self.watch()
        self.byte = ctypes.create_string_buffer(1)
        self.read = ctypes.CDLL(None, use_errno=True).read
        self.read.argtypes = (ctypes.c_int, ctypes.c_void_p, ctypes.c_size_t)
        self.read.restype = ctypes.c_ssize_t
        signal.signal(signal.SIGALRM, lambda *_: None)
        signal.pthread_sigmask(signal.SIG_UNBLOCK, {signal.SIGALRM})

    def take(self):
        if not self.readable.poll(0):
            return None
        # A competing reader can drain the pipe after poll. A periodic timer
        # interrupts read even if its first tick landed just before the syscall.
        # libc exposes EINTR; Python os.read would automatically restart here.
        # The handler never raises: once read succeeds, the byte belongs to us.
        signal.setitimer(signal.ITIMER_REAL, 0.025, 0.025)
        try:
            n = self.read(self.read_fd, self.byte, 1)
            error = ctypes.get_errno()
        finally:
            signal.setitimer(signal.ITIMER_REAL, 0)
        if n == 1:
            return self.byte.raw
        if n == 0:
            raise OSError("jobserver pipe closed")
        if error in (errno.EINTR, errno.EAGAIN, errno.EWOULDBLOCK):
            return None
        raise OSError(error, os.strerror(error))


def connect(auth):
    if auth.startswith("fifo:"):
        return Fifo(auth)
    if not re.fullmatch(r"-?[0-9]+,-?[0-9]+", auth):
        raise ValueError("expected GNU make FIFO or read_fd,write_fd jobserver")
    read_fd, write_fd = map(int, auth.split(","))
    if min(read_fd, write_fd) < 0:  # Make explicitly disabled this recipe's pipe.
        return None
    return InheritedPipe(read_fd, write_fd)


def read_tasks(stream):
    tasks = []
    for n, line in enumerate(stream, 1):
        if not line.strip():
            continue
        try:
            argv = json.loads(line)
        except json.JSONDecodeError as exc:
            raise ValueError(f"line {n}: {exc.msg}") from exc
        if (not isinstance(argv, list) or not argv or not all(
                isinstance(s, str) and "\0" not in s for s in argv) or not argv[0]):
            raise ValueError(f"line {n}: expected a non-empty array of argv strings")
        try:
            for argument in argv:
                os.fsencode(argument)
        except UnicodeEncodeError as exc:
            raise ValueError(f"line {n}: argument cannot be encoded for exec") from exc
        tasks.append((n, argv))
    return tasks


# Only a direct, cooperating client announces that it owns recursive cleanup.
PARENT_CHANNEL = "MAKE_SEATS_PARENT_CHANNEL"
LEAF_GRACE = 0.25
CLIENT_GRACE = 2.5


def announce_client(server=None):
    channel = os.environ.pop(PARENT_CHANNEL, "")
    parent, _, descriptor = channel.partition(",")
    if parent != str(os.getppid()) or not re.fullmatch(r"[0-9]{1,10}", descriptor):
        return
    fd = int(descriptor)
    if not 2 < fd <= 2**31 - 1 or (server and fd in (server.read_fd, server.write_fd)):
        return
    try:
        info = os.fstat(fd)
        if not stat.S_ISFIFO(info.st_mode) or fcntl.fcntl(fd, fcntl.F_GETFL) & os.O_ACCMODE != os.O_WRONLY:
            return
    except OSError:
        return
    try:
        os.write(fd, b"R")
    finally:
        os.close(fd)


def spawn_job(argv, jobserver_fds):
    # Separate channels tie each acknowledgement to one direct process, including
    # a wrapper that execs a client without changing its PID.
    reader, writer = os.pipe()
    try:
        os.set_blocking(reader, False)
        env = dict(os.environ, **{PARENT_CHANNEL: f"{os.getpid()},{writer}"})
        proc = subprocess.Popen(argv, env=env, stdin=subprocess.DEVNULL, stdout=sys.stderr,
                                start_new_session=True, pass_fds=(*jobserver_fds, writer))
    except BaseException:
        os.close(reader)
        raise
    finally:
        os.close(writer)
    return proc, reader


def signal_group(proc, signum):
    try:
        os.killpg(proc.pid, signum)
    except ProcessLookupError:
        pass


class Runner:
    def __init__(self, tasks, server, jobs, events):
        self.tasks = tasks
        self.server = server
        self.jobs = jobs
        self.events = events
        self.index = 0
        self.active = {}
        self.counts = Counter()
        self.implicit_busy = False
        self.stop_signal = 0

    def interrupt(self, signum, frame):
        self.stop_signal = self.stop_signal or signum

    def event(self, event, line, slot, token, **extra):
        if self.events:
            record = dict(event=event, time_ns=time.monotonic_ns(), line=line, slot=slot, **extra)
            if token is not None:
                record["hex"] = token.hex()
            print(json.dumps(record), file=self.events, flush=True)

    def release(self, line, slot, token):
        if token is not None:
            self.server.give(token)
        if slot == "implicit":
            self.implicit_busy = False
        self.event("release", line, slot, token)

    def report(self, line, status, **extra):
        self.counts[status] += 1
        print(json.dumps(dict(type="task", line=line, status=status, **extra)), flush=True)

    def launch(self):
        line, argv = self.tasks[self.index]
        token = None
        if self.server and self.implicit_busy:
            token = self.server.take()
            if token is None:
                return False
            slot = self.server.kind
        elif self.server:
            slot = "implicit"
            self.implicit_busy = True
        else:
            slot = "local"
        self.index += 1
        proc = None
        try:
            self.event("acquire", line, slot, token)
            if self.stop_signal:
                self.report(line, "skipped")
                return True
            proc, channel = spawn_job(argv, self.server.pass_fds if self.server else ())
            self.active[proc] = (line, slot, token, channel)
            self.event("start", line, slot, token, pid=proc.pid)
        except OSError as exc:
            if proc is not None:
                raise
            self.report(line, "launch_error", error=str(exc), errno=exc.errno)
        finally:
            if proc is None:
                self.release(line, slot, token)
        return True

    def reap(self, proc, code):
        line, slot, token, channel = self.active.pop(proc)
        os.close(channel)
        self.release(line, slot, token)
        self.report(line, "ok" if code == 0 else "failed", returncode=code)

    def terminate(self):
        deadline = time.monotonic() + CLIENT_GRACE
        for proc in self.active:
            signal_group(proc, signal.SIGTERM)
        time.sleep(LEAF_GRACE)
        clients = []
        for proc, (_, _, _, channel) in self.active.items():
            try:
                registered = os.read(channel, 1) == b"R"
            except BlockingIOError:
                registered = False
            if registered:
                clients.append(proc)
            else:
                # Keep its leader unreaped until after signalling the whole group.
                signal_group(proc, signal.SIGKILL)
        # A cooperating client may itself be escalating its leaves. Its exit
        # acknowledges that it has reaped them and returned their exact bytes.
        for proc in clients:
            try:
                proc.wait(timeout=max(0, deadline - time.monotonic()))
            except subprocess.TimeoutExpired:
                signal_group(proc, signal.SIGKILL)
        # Even a failed output stream must not prevent later tokens being returned.
        first_error = None
        for proc in list(self.active):
            try:
                self.reap(proc, proc.wait())
            except OSError as exc:
                first_error = first_error or exc
        if first_error is not None:
            raise first_error

    def run(self):
        try:
            while not self.stop_signal:
                for proc in list(self.active):
                    code = proc.poll()
                    if code is not None:
                        self.reap(proc, code)
                pending = self.index < len(self.tasks)
                if not pending and not self.active:
                    break
                if pending and (self.server or len(self.active) < self.jobs):
                    if self.launch():
                        continue
                # Bounded waits: a released implicit seat must also wake progress.
                if self.server and pending:
                    self.server.readable.poll(25)
                else:
                    time.sleep(0.025)
        finally:
            if self.active:
                self.terminate()
        for line, _ in self.tasks[self.index:]:
            self.report(line, "skipped")
        code = (128 + self.stop_signal if self.stop_signal else
                int(any(k != "ok" for k in self.counts)))
        print(json.dumps(dict(type="summary", total=len(self.tasks), counts=self.counts,
                              exit=code)), flush=True)
        return code


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", help="UTF-8 JSONL file, or - for stdin")
    parser.add_argument("--jobs", type=int, help="standalone parallelism (default 1)")
    parser.add_argument("--events", type=Path, help="write slot events as JSONL")
    args = parser.parse_args()
    flags = os.environ.get("MAKEFLAGS", "")
    compact = flags.partition(" ")[0]
    # A + recipe is invoked even under make -n, -q or -t.
    if compact.isalpha() and any(flag in compact for flag in "nqt"):
        return int("q" in compact)
    auth = auth_from(flags)
    if args.jobs is not None:
        if args.jobs < 1 or auth is not None or os.environ.get("MAKELEVEL", "0") not in ("", "0"):
            parser.error("--jobs requires standalone mode and a positive count")
    server = None
    events = None
    try:
        if args.manifest == "-":
            tasks = read_tasks(sys.stdin)
        else:
            with open(args.manifest, encoding="utf-8") as stream:
                tasks = read_tasks(stream)
        if auth is not None:
            server = connect(auth)
        if args.events:
            events = args.events.open("x", encoding="utf-8")
        runner = Runner(tasks, server, args.jobs or 1, events)
        for sig in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP):
            signal.signal(sig, runner.interrupt)
        announce_client(server)  # Handlers are live; no child or borrowed token exists yet.
        return runner.run()
    except (OSError, ValueError) as exc:
        print(f"seats: {exc}", file=sys.stderr)
        return 2
    finally:
        if server:
            server.close()
        if events:
            events.close()


if __name__ == "__main__":
    sys.exit(main())
