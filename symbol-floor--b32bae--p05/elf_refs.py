"""Extract version-index-qualified provider evidence from GNU readelf output."""
import re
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


def extract(path, label):
    outputs = []
    for option in ("--dyn-syms", "--version-info"):
        result = execute(["readelf", option, "--wide", "--", str(path)])
        if result.returncode:
            raise ValueError(result.stderr.strip())
        outputs.append(result.stdout)
    if "'.dynsym'" not in outputs[0]:
        raise ValueError("no ELF dynamic symbol table found")
    return parse(label, *outputs)
