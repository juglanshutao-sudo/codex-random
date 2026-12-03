#!/usr/bin/env python3
"""Replay a scheduled sequence of operations on seekable read-only files."""

import argparse
import copy
import json
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass


class InputError(ValueError):
    pass


REQUIRED = {
    "open": {"fd", "path"}, "dup": {"fd", "to"}, "dup2": {"fd", "to"},
    "fork": {"child"}, "seek": {"fd", "offset", "whence"},
    "read": {"fd", "count"}, "close": {"fd"}, "set_cloexec": {"fd", "value"}
}
EXPECTED = {"error", "hex", "offset"}


def unique_object(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise InputError(f"duplicate JSON key {key!r}")
        obj[key] = value
    return obj


def read_spec(document):
    if not isinstance(document, dict) or set(document) != {"files", "steps"}:
        raise InputError("top level must contain exactly files and steps")
    if not isinstance(document["files"], dict) or not isinstance(document["steps"], list):
        raise InputError("files must be an object and steps a list")
    files = {}
    for path, source in document["files"].items():
        if not path:
            raise InputError("file names must have at least one character")
        if isinstance(source, str):
            files[path] = source.encode("utf-8")
        elif isinstance(source, dict) and set(source) == {"hex"} and isinstance(source["hex"], str):
            try:
                files[path] = bytes.fromhex(source["hex"])
            except ValueError as exc:
                raise InputError(f"invalid hex for {path!r}") from exc
        else:
            raise InputError(f"invalid content for {path!r}")
    processes = {"parent"}
    steps = []
    for index, raw in enumerate(document["steps"], 1):
        prefix = f"step {index}: "
        if not isinstance(raw, dict) or not isinstance(raw.get("op"), str) or raw["op"] not in REQUIRED:
            raise InputError(prefix + "unknown operation")
        step = {"p": "parent", **raw}
        op = step["op"]
        allowed = REQUIRED[op] | {"op", "p", "expect"}
        if op == "open":
            allowed.add("cloexec")
        if set(step) - allowed or REQUIRED[op] - set(step):
            raise InputError(prefix + f"wrong fields for {op} (required: {sorted(REQUIRED[op])})")
        for key in {"p", "fd", "path", "to", "child"} & set(step):
            if not isinstance(step[key], str) or not step[key]:
                raise InputError(prefix + key + " must be a nonempty string")
        if step["p"] not in processes:
            raise InputError(prefix + "unknown process " + repr(step["p"]))
        if op == "fork":
            if step["child"] in processes:
                raise InputError(prefix + "child name already used")
            processes.add(step["child"])
        for key in {"cloexec", "value"} & set(step):
            if type(step[key]) is not bool:
                raise InputError(prefix + key + " must be boolean")
        if op == "read" and (type(step["count"]) is not int or not 0 <= step["count"] <= 1048576):
            raise InputError(prefix + "count must be an integer from 0 to 1048576")
        if op == "seek" and (type(step["offset"]) is not int or abs(step["offset"]) > 2**40
                             or step["whence"] not in ("SET", "CUR", "END")):
            raise InputError(prefix + "seek requires SET/CUR/END and integer offset within ±2^40")
        if "expect" in step:
            check = step["expect"]
            if not isinstance(check, dict) or not check or set(check) - EXPECTED:
                raise InputError(prefix + "expect accepts error, hex, offset")
            if ("hex" in check and not isinstance(check["hex"], str)
                    or "offset" in check and type(check["offset"]) is not int
                    or "error" in check and not isinstance(check["error"], str)):
                raise InputError(prefix + "invalid expected value")
        steps.append(step)
    return files, steps


@dataclass
class Description:
    path: str
    offset: int = 0


class Model:
    def __init__(self, files, domain):
        self.files = files
        self.domain = domain
        self.processes = {"parent": {}}
        self.descriptions = {}

    def apply(self, step, index):
        table = self.processes[step["p"]]
        op = step["op"]
        fd = step.get("fd")
        if op == "fork":
            self.processes[step["child"]] = table.copy()
            return {}
        if op == "open":
            if fd in table:
                return {"error": "SLOT_BUSY"}
            if step["path"] not in self.files:
                return {"error": "ENOENT"}
            name = f"d{index}"
            self.descriptions[name] = Description(step["path"])
            table[fd] = (name, step.get("cloexec", False))
            return {}
        if fd not in table:
            return {"error": "EBADF"}
        name, _ = table[fd]
        desc = self.descriptions[name]
        if op in ("dup", "dup2"):
            dest = step["to"]
            if op == "dup" and dest in table:
                return {"error": "SLOT_BUSY"}
            if fd != dest:
                table[dest] = (name, False)
        elif op == "close":
            del table[fd]
        elif op == "set_cloexec":
            table[fd] = (name, step["value"])
        elif op == "read":
            data = self.files[desc.path][desc.offset:desc.offset + step["count"]]
            desc.offset += len(data)
            return {"hex": data.hex(), "offset": desc.offset}
        elif op == "seek":
            base = {"SET": 0, "CUR": desc.offset, "END": len(self.files[desc.path])}[step["whence"]]
            new_offset = base + step["offset"]
            if new_offset < 0:
                return {"error": "EINVAL"}
            if new_offset > self.domain["maximum"]:
                return {"error": self.domain["overflow_error"]}
            desc.offset = new_offset
            return {"offset": desc.offset}
        return {}

    def snapshot(self):
        counts = Counter(name for table in self.processes.values() for name, _ in table.values())
        self.descriptions = {name: desc for name, desc in self.descriptions.items() if counts[name]}
        processes = {p: {fd: {"ofd": name, "cloexec": flag} for fd, (name, flag) in table.items()}
                     for p, table in self.processes.items()}
        descriptions = {name: {"path": d.path, "offset": d.offset, "refs": counts[name]}
                        for name, d in self.descriptions.items()}
        return {"processes": processes, "descriptions": descriptions}


def observable(state):
    return {p: {fd: {"cloexec": entry["cloexec"], "offset": state["descriptions"][entry["ofd"]]["offset"]}
                for fd, entry in table.items()} for p, table in state["processes"].items()}


def differences(want, got, path=""):
    if isinstance(want, dict) and isinstance(got, dict):
        result = []
        for key in sorted(want.keys() | got.keys()):
            subpath = path + "/" + key.replace("~", "~0").replace("/", "~1")
            if key not in want or key not in got:
                result.append({"field": subpath, "expected_present": key in want, "actual_present": key in got})
            else:
                result.extend(differences(want[key], got[key], subpath))
        return result
    return [] if want == got else [{"field": path, "expected": want, "actual": got}]


def model_groups(state):
    bindings = defaultdict(list)
    for proc, table in state["processes"].items():
        for fd, binding in table.items():
            bindings[binding["ofd"]].append([proc, fd])
    return sorted(sorted(group) for group in bindings.values())


def replay(files, steps, kernel=None, probe_aliases=False):
    domain = kernel.domain if kernel is not None else {
        "basis": "signed-64-model", "maximum": (1 << 63) - 1, "overflow_error": "EOVERFLOW"}
    model = Model(files, domain)
    rows = []
    failures = []
    for index, step in enumerate(steps, 1):
        result = model.apply(step, index)
        state = model.snapshot()
        row = {"step": index, "action": step, "result": result, **state}
        for key, value in step.get("expect", {}).items():
            if key not in result or result[key] != value:
                failures.append({"step": index, "source": "expect", "field": "/" + key,
                                 "expected": value, "actual": result.get(key)})
        if kernel is not None:
            actual = kernel.apply(step)
            snapshot = kernel.snapshot()
            row["kernel"] = {"result": actual, "processes": snapshot}
            issues = differences({"result": result, "processes": observable(state)}, row["kernel"])
            if probe_aliases:
                probe = kernel.probe_aliases(snapshot)
                row["ofd_probe"] = probe
                expected_groups = model_groups(state)
                if expected_groups != probe["groups"]:
                    issues.append({"field": "/ofd_groups", "expected": expected_groups, "actual": probe["groups"]})
            failures.extend({"step": index, "source": "kernel", **issue} for issue in issues)
        rows.append(row)
    return {"kernel_checked": kernel is not None, "offset_domain": domain, "steps": rows, "differences": failures}


def pretty(report):
    for row in report["steps"]:
        action = row["action"]
        detail = " ".join(f"{key}={json.dumps(val, ensure_ascii=False)}" for key, val in action.items()
                          if key not in {"p", "op", "expect"})
        result = row["result"]
        outcome = json.dumps(result, ensure_ascii=False) if result else "ok"
        print(f'{row["step"]:>3}  {action["p"]}  {action["op"]} {detail}  →  {outcome}')
        for proc, table in row["processes"].items():
            entries = [f'{fd}={entry["ofd"]}@{row["descriptions"][entry["ofd"]]["offset"]}'
                       + ("[C]" if entry["cloexec"] else "") for fd, entry in table.items()]
            print(f'     {proc}: ' + (", ".join(entries) or "∅"))
        if "ofd_probe" in row:
            print("     kernel cursor groups:", json.dumps(row["ofd_probe"]["groups"], ensure_ascii=False))
    print(f'{len(report["steps"])} steps | kernel={"on" if report["kernel_checked"] else "off"}'
          f' | differences={len(report["differences"])}')
    if report["differences"]:
        print("first difference:", json.dumps(report["differences"][0], ensure_ascii=False))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trace", help="trace JSON path, or - for stdin")
    parser.add_argument("--kernel", action="store_true", help="cross-check on a POSIX host with fork")
    parser.add_argument("--probe-aliases", action="store_true",
                        help="use real reversible seeks after each step to identify shared cursors (implies --kernel)")
    parser.add_argument("--json", action="store_true", help="emit the entire machine-readable report")
    args = parser.parse_args()
    try:
        if args.trace == "-":
            spec = json.load(sys.stdin, object_pairs_hook=unique_object)
        else:
            with open(args.trace, encoding="utf-8") as stream:
                spec = json.load(stream, object_pairs_hook=unique_object)
        files, steps = read_spec(spec)
        if args.kernel or args.probe_aliases:
            from kernel_replay import Kernel
            with Kernel(files) as kernel:
                report = replay(files, steps, kernel, args.probe_aliases)
        else:
            report = replay(files, steps)
    except (OSError, ValueError, RuntimeError, EOFError) as exc:
        print(f"shared-offset: {exc}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        pretty(report)
    return 1 if report["differences"] else 0


if __name__ == "__main__":
    sys.exit(main())
