#!/usr/bin/env python3
"""POSIX GNU make FIFO client. Task input and machine output use JSON Lines."""
import argparse
from collections import Counter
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
        if word.startswith("--jobserver-auth="):
            auth = word.partition("=")[2]
    return auth


class Fifo:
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
            self.readable = select.poll()
            self.readable.register(self.read_fd, select.POLLIN)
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

    def give(self, token):
        if os.write(self.write_fd, token) != 1:
            raise OSError("short write returning jobserver token")

    def close(self):
        os.close(self.write_fd)
        os.close(self.read_fd)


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


class Runner:
    def __init__(self, tasks, fifo, jobs, events):
        self.tasks = tasks
        self.fifo = fifo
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
            self.fifo.give(token)
        if slot == "implicit":
            self.implicit_busy = False
        self.event("release", line, slot, token)

    def report(self, line, status, **extra):
        self.counts[status] += 1
        print(json.dumps(dict(type="task", line=line, status=status, **extra)), flush=True)

    def launch(self):
        line, argv = self.tasks[self.index]
        token = None
        if self.fifo and self.implicit_busy:
            token = self.fifo.take()
            if token is None:
                return False
            slot = "fifo"
        elif self.fifo:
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
            proc = subprocess.Popen(argv, stdin=subprocess.DEVNULL, stdout=sys.stderr,
                                    start_new_session=True)
            self.active[proc] = (line, slot, token)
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
        line, slot, token = self.active.pop(proc)
        self.release(line, slot, token)
        self.report(line, "ok" if code == 0 else "failed", returncode=code)

    def terminate(self):
        # Each leaf is a process-group leader. Give every group a short grace period.
        groups = [proc.pid for proc in self.active]
        for sig in (signal.SIGTERM, signal.SIGKILL):
            for group in groups:
                try:
                    os.killpg(group, sig)
                except ProcessLookupError:
                    pass
            if groups and sig == signal.SIGTERM:
                time.sleep(0.25)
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
                if pending and (self.fifo or len(self.active) < self.jobs):
                    if self.launch():
                        continue
                # No blocking read: a released implicit seat must also wake progress.
                if self.fifo and pending:
                    self.fifo.readable.poll(25)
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
    auth = auth_from(os.environ.get("MAKEFLAGS", ""))
    if args.jobs is not None:
        if args.jobs < 1 or auth is not None or os.environ.get("MAKELEVEL", "0") not in ("", "0"):
            parser.error("--jobs requires standalone mode and a positive count")
    fifo = None
    events = None
    try:
        if args.manifest == "-":
            tasks = read_tasks(sys.stdin)
        else:
            with open(args.manifest, encoding="utf-8") as stream:
                tasks = read_tasks(stream)
        if auth is not None:
            fifo = Fifo(auth)
        if args.events:
            events = args.events.open("x", encoding="utf-8")
        runner = Runner(tasks, fifo, args.jobs or 1, events)
        for sig in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP):
            signal.signal(sig, runner.interrupt)
        return runner.run()
    except (OSError, ValueError) as exc:
        print(f"seats: {exc}", file=sys.stderr)
        return 2
    finally:
        if fifo:
            fifo.close()
        if events:
            events.close()


if __name__ == "__main__":
    sys.exit(main())
