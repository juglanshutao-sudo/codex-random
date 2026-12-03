"""Compare the model with separately written native CLOS methods, live or from the captured stdout."""
import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import quartet

CASES = (
    ("xy-cross", "a1", "b1"), ("yx-cross", "a1", "b1"),
    ("around-cut", "a1", "b1"), ("one-primary", "a2", "b1"),
    ("next-at-bottom", "a1", "b2"), ("no-primary", "a2", "b2"),
    ("orphan-cut", "a2", "b2"), ("empty", "a1", "b1"),
)
NATIVE_ERRORS = {"NO-NEXT-METHOD-ERROR": "no-next-method",
                 "NO-PRIMARY-METHOD-ERROR": "no-primary-method",
                 "NO-APPLICABLE-METHOD-ERROR": "no-applicable-method"}


def model_case(name, x, y):
    spec = quartet.read_json(ROOT / "examples/native-quartet.json")
    spec["args"] = [x, y]
    if name == "yx-cross":
        spec["order"] = ["y", "x"]
    elif name == "around-cut":
        spec["methods"][0]["body"] = [{"record": "outer"}, {"value": "sealed"}]
    elif name == "orphan-cut":
        spec["methods"] = [dict(id="orphan", group="around", on=["root-a", "root-b"],
                                body=[{"record": "orphan"}, {"value": "sealed"}])]
    elif name == "empty":
        spec["methods"] = []
    return quartet.evaluate(spec)


def check(raw):
    native = {}
    for line in raw.splitlines():
        name, status, outcome, marks = line.split("|")
        if name in native:
            raise ValueError(f"repeated native case {name}")
        native[name] = (status, outcome, marks.split(",") if marks else [])
    if set(native) != {name for name, _, _ in CASES}:
        raise ValueError("native case set differs")
    for name, x, y in CASES:
        model = model_case(name, x, y)
        marks = [e["text"] for e in model["events"] if e["event"] == "record"]
        result = model["value"] if model["status"] == "returned" else model["error"]["code"]
        status, native_value, native_marks = native[name]
        value = NATIVE_ERRORS[native_value] if status == "error" else native_value
        if (status, value, native_marks) != (model["status"], result, marks):
            raise ValueError(f"{name} native={native[name]} model={(model['status'], result, marks)}")
        print(f"{name:16} {result:22} {len(marks):2} marks matched")
    print(f"{len(CASES)} cases matched")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--sbcl", help="start this SBCL executable and compare its fresh stdout")
    cli.add_argument("--core", help="core file for a relocated SBCL binary")
    args = cli.parse_args()
    if args.core and not args.sbcl:
        cli.error("--core requires --sbcl")
    if args.sbcl:
        runtime = [args.sbcl] + (["--core", args.core] if args.core else [])
        version = subprocess.run(runtime + ["--version"], check=True, text=True, capture_output=True)
        print("Live native CLOS:", version.stdout.strip())
        completed = subprocess.run(runtime + ["--script", str(ROOT / "tests/native-quartet.lisp")],
                                   check=True, text=True, stdout=subprocess.PIPE)
        raw = completed.stdout
    else:
        print("Captured native CLOS: SBCL 2.5.2.debian (evidence/v3-native.txt)")
        raw = (ROOT / "evidence/v3-native.txt").read_text(encoding="utf-8")
    check(raw)
