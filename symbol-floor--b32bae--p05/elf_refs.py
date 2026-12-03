"""Extract version-index-qualified provider evidence from GNU readelf output."""
from pathlib import Path
import os
import re
import stat
from debian_symbols import execute


def parse(binary, symbols, needs):
    providers = {}
    current = None
    in_needs = False
    for line in needs.splitlines():
        if line.startswith("Version ") and "section" in line:
            in_needs = line.startswith("Version needs section ")
            current = None
        if not in_needs:
            continue
        header = re.search(r"\bFile:\s*(\S+)\s+Cnt:", line)
        if header:
            current = header[1]
        item = re.search(r"\bName:\s*(\S+).*\bVersion:\s*(\d+)\b", line)
        if item and current:
            providers.setdefault((item[2], item[1]), set()).add(current)
    refs = []
    for line in symbols.splitlines():
        fields = line.split(None, 7)
        if len(fields) != 8 or fields[6] != "UND":
            continue
        if fields[4] not in ("GLOBAL", "WEAK", "UNIQUE"):
            raise ValueError(f"unsupported undefined symbol binding in {line.strip()}")
        decorated = re.fullmatch(r"(\S+?)(?:\s+\((\d+)\))?", fields[7].strip())
        if not decorated:
            raise ValueError(f"unreadable dynamic symbol in {line.strip()}")
        name, marker, abi = decorated[1].rpartition("@")
        if not marker:
            name, abi = abi, "Base"
        candidates = sorted(providers.get((decorated[2], abi), set()))
        refs.append({"binary": binary, "symbol": name, "abi": abi,
                     "binding": "weak" if fields[4] == "WEAK" else "strong",
                     "soname": candidates[0] if len(candidates) == 1 else None,
                     "version_index": decorated[2], "providers": candidates})
    return refs


def read_table(path, option):
    result = execute(["readelf", option, "--wide", "--", str(path)])
    diagnostics = result.stderr.strip()
    if result.returncode or diagnostics:
        raise ValueError(f"{path}: {diagnostics or 'readelf failed'}")
    return result.stdout


def extract(path, label, skip_static=False):
    symbols = read_table(path, "--dyn-syms")
    if "'.dynsym'" not in symbols:
        if skip_static:
            segments = read_table(path, "--program-headers")
            if any(line.split()[:1] == ["DYNAMIC"] for line in segments.splitlines()):
                raise ValueError(f"{label}: dynamic program segment has no readable .dynsym section")
            return None
        raise ValueError(f"{label}: no ELF dynamic symbol table found")
    return parse(label, symbols, read_table(path, "--version-info"))


def package_references(root):
    """Walk an installed package tree in deterministic order; keep installation paths."""
    if not root.is_dir():
        raise ValueError(f"package root must be an existing directory: {root}")

    def walk_error(error):
        raise error

    inputs, refs = [], []
    objects = 0
    for folder, dirs, files in os.walk(root, onerror=walk_error, followlinks=False):
        dirs.sort()
        for name in sorted(files):
            path = Path(folder) / name
            if not stat.S_ISREG(path.lstat().st_mode):
                continue
            inputs.append(("package input", path))
            with path.open("rb") as f:
                if f.read(4) != b"\x7fELF":
                    continue
            label = path.relative_to(root).as_posix()
            imports = extract(path, label, skip_static=True)
            if imports is not None:
                refs.extend(imports)
                objects += 1
    if not objects:
        raise ValueError(f"no ELF dynamic symbol tables in package tree {root}")
    return refs, objects, inputs
