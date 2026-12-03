"""Extract factual import pairs, including conditional imports, from a local CPython installation."""
import ast
import hashlib
import json
import sys
import sysconfig
from pathlib import Path

MODULES = "tarfile gzip glob fnmatch shutil contextlib os stat functools operator re zipfile pathlib".split()


def main():
    stdlib = Path(sysconfig.get_path("stdlib"))
    evidence, edges = {}, set()
    for module in MODULES:
        path = stdlib / f"{module}.py"
        if not path.is_file():
            path = stdlib / module / "__init__.py"
        raw = path.read_bytes()
        evidence[str(path.relative_to(stdlib))] = hashlib.sha256(raw).hexdigest()
        for item in ast.walk(ast.parse(raw)):
            names = []
            if isinstance(item, ast.Import):
                names = [part.name for part in item.names]
            elif isinstance(item, ast.ImportFrom) and not item.level and item.module:
                names = [item.module]
            for name in names:
                dependency = name.split(".")[0]
                if dependency in MODULES and dependency != module:
                    edges.add((module, dependency))
    out = Path(__file__).parent
    with (out / "stdlib.jsonl").open("w") as stream:
        for edge in sorted(edges):
            print(json.dumps({"time": 0, "relation": "dep", "row": edge, "signed_count": 1}), file=stream)
        print(json.dumps({"frontier": 1}), file=stream)
    (out / "stdlib-manifest.json").write_text(json.dumps({
        "version": sys.version.split()[0], "edges": len(edges), "source_sha256": evidence
    }, indent=2) + "\n")


if __name__ == "__main__":
    main()
