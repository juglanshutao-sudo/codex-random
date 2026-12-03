"""Independent editor workflow and raw Pandoc process; start in the project root."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

def run(*args, **kwargs):
    return subprocess.run(args, capture_output=True, text=True, **kwargs)

with tempfile.TemporaryDirectory() as scratch:
    root = Path(scratch)
    def write(name, value):
        path = root / name
        path.write_text(json.dumps(value))
        return path
    collabs = [{"family": f, "given": g} for f,g in (("Cole","Jane"), ("Park","Kim"), ("Singh","Raj"), ("Wu","Min"))]
    def book(key, authors):
        return {"id": key, "title": key, "issued": {"date-parts": [[2024]]}, "type": "book", "author": authors}
    for name, group in [
        ("prefix", [book("a", collabs[:3]), book("b", collabs)]),
        ("initial", [book("a", [{"family":"Cole","given":"J"}]), book("b", [{"family":"Cole","given":"J."}])]),
        ("standard", [book("a", [collabs[0]]), book("b", [{"family":"Cole","given":"Mia"}])]),
    ]:
        titles = [r["id"] for r in group]
        lib = write("library.json", group)
        sel = write("cited.json", titles)
        for style in ("editor", "suffix"):
            report = root / "report.json"
            p = run(sys.executable, "-B", "lens.py", "analyze", lib, sel, "--style", style, "--format", "json", "-o", report)
            p.check_returncode()
            reopened = run(sys.executable, "-B", "lens.py", "show", report)
            reopened.check_returncode()
            labels = [row["final"] for row in json.loads(report.read_text())["rows"]]
            assert all(label in reopened.stdout for label in labels)
            manuscript = "---\nsuppress-bibliography: true\n---\n\n" + "\n\n".join(f"[@{k}]" for k in titles)
            oracle = run("pandoc", "--citeproc", "--bibliography", lib, "--csl", f"styles/{style}.csl",
                         "-f", "markdown", "-t", "plain", "--wrap=none", input=manuscript)
            oracle.check_returncode()
            ref = oracle.stdout.strip().split("\n\n")
            print(name, style, "match" if ref == labels else "DIFF", "CLI", labels, "PANDOC", ref)
        if name == "prefix":
            # Repair the longer article's author list; both should now carry year suffixes.
            fixed = [group[0], book("b",collabs[:3])]
            dst = root / "impact.json"
            p = run(sys.executable, "-B", "lens.py", "compare", lib, write("revised.json",fixed), sel,
                    "--format", "json", "-o", dst)
            p.check_returncode()
            print("revised", json.loads(dst.read_text())["changes"])
            assert len(json.loads(dst.read_text())["changes"]) == 2
    invalid = run(sys.executable, "-B", "lens.py", "analyze", lib, write("bad.json", titles + ["absent"]))
    print("unknown ID exit", invalid.returncode, invalid.stderr.strip())
    assert invalid.returncode == 2
