"""Check the local delivery files for the 16 slots in this batch."""
import argparse
import hashlib
import json
import re
import shlex
from collections import defaultdict
from pathlib import Path
from urllib.parse import quote, unquote, urlsplit


BATCH = "20261202-b9067e688427"
SLOTS = tuple(f"P{number:02d}" for number in range(1, 17))
SOURCE_TYPES = set("""
.py .js .mjs .cjs .jsx .ts .tsx .html .htm .c .h .cc .cpp .cxx .hpp .rs .go
.rb .java .kt .swift .sh .bash .r .jl .lua .sql .awk .hs .ex .exs .zig .cs .s
.wgsl .glsl .scad .pde .gd .scala .erl .fs .fsx .clj .ml .html5 .ipynb
""".split())
NON_SOURCE_DIRS = set("test tests fixtures examples demo demos evidence reviews docs node_modules .venv dist build __pycache__".split())
MARKDOWN_LINK = re.compile(
    r"""\]\(\s*(?:<([^>]+)>|((?:[^\s()\\]|\\.|\([^()]*\))+))"""
    r"""(?:\s+(?:"[^"]*"|'[^']*'|\([^)]*\)))?\s*\)"""
    r"""|^\s{0,3}\[[^\]\n]+\]:\s*(?:<([^>]+)>|(\S+))""", re.MULTILINE
)


def contained(path, root):
    path = path.resolve()
    if not path.is_relative_to(root):
        raise ValueError(f"path escapes repository: {path}")
    return path


def file_content(path, root):
    path = contained(path, root)
    if not path.is_file():
        raise ValueError(f"missing file: {path.relative_to(root)}")
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(65536), b""):
            if chunk.strip():
                return path
    raise ValueError(f"empty file: {path.relative_to(root)}")


def read_json(path, root, expected):
    path = file_content(path, root)
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, expected):
        raise ValueError(f"{path.relative_to(root)} must contain a JSON {expected.__name__}")
    return data


def local_link(value, origin, root, *, artifact=False):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("missing local path")
    url = urlsplit(value)
    if url.scheme or url.netloc:
        if artifact or url.scheme == "file":
            raise ValueError(f"expected a repository-relative path: {value}")
        return None
    if not url.path and not artifact:
        return None
    path = Path(unquote(url.path))
    if path.is_absolute():
        raise ValueError(f"absolute path: {value}")
    target = contained(origin / path, root)
    if target.is_dir():
        if not artifact:
            return target
        # Older review links and multi-file demos may point to a directory.
        for child in target.rglob("*"):
            if not child.is_file():
                continue
            child = contained(child, root)
            try:
                file_content(child, root)
            except ValueError:
                continue
            return target
        raise ValueError(f"empty directory: {value}")
    return file_content(target, root)


def markdown_targets(body):
    body = re.sub(r"^\s*(`{3,}|~{3,})[^\n]*\n.*?^\s*\1\s*$", "", body, flags=re.M | re.S)
    body = re.sub(r"(`+)[^`\n]*?\1", "", body)
    for match in MARKDOWN_LINK.finditer(body):
        yield next(group for group in match.groups() if group is not None)


def check_doc(path, root, issues):
    if path.is_file() and path.suffix.lower() == ".md":
        for link in markdown_targets(path.read_text(encoding="utf-8")):
            try:
                local_link(link, path.parent, root)
            except (OSError, ValueError, RuntimeError) as error:
                issues.append(f"{path.relative_to(root)} link {link!r}: {error}")


def has_source(project, root):
    for path in project.rglob("*"):
        if path.suffix.lower() not in SOURCE_TYPES:
            continue
        if NON_SOURCE_DIRS.intersection(path.relative_to(project).parts[:-1]):
            continue
        if path.name.startswith("test_") or path.stem.endswith("_test"):
            continue
        if path.is_file() and path.stat().st_size:
            try:
                file_content(path, root)
            except ValueError:
                continue
            return True
    return False


def launch_file(instructions):
    """Identify an explicit local launcher without evaluating a free-form command."""
    try:
        words = shlex.split(instructions)
    except ValueError:
        return None
    if not words:
        return None
    first = words[0]
    if first.startswith("./") or (len(words) == 1 and Path(first).suffix.lower() in SOURCE_TYPES | {".md", ".txt"}):
        return first
    if Path(first).name in {"python", "python3", "node", "ruby", "bash", "sh"}:
        for word in words[1:]:
            if word in {"-m", "-c", "-e", "--eval", "-X", "-W"}:
                return None
            if not word.startswith("-"):
                return word if Path(word).suffix.lower() in SOURCE_TYPES else None
    return None


def check_project(slot, brief, project, root, issues):
    if not project.is_dir():
        raise ValueError(f"missing project directory: {brief['directory']}")
    meta = read_json(project / "project.json", root, dict)
    expected = {"batch_id": BATCH, "project_id": f"{BATCH}-{slot}", "category": brief.get("category")}
    for optional, value in (("slot", slot), ("project_path", brief["directory"])):
        if optional in meta:
            expected[optional] = value
    for key, value in expected.items():
        if not value or meta.get(key) != value:
            issues.append(f"project.json {key} should be {value!r}, got {meta.get(key)!r}")
    if not isinstance(meta.get("run"), str) or not meta["run"].strip():
        issues.append("missing run instructions in project.json")
    else:
        launcher = launch_file(meta["run"])
        if launcher:
            try:
                file_content(project / launcher, root)
            except (OSError, RuntimeError, ValueError) as error:
                issues.append(f"run: {error}")
    if not has_source(project, root):
        issues.append("missing nonempty implementation source")
    for key, target in (("README", "README.md"), ("demo", meta.get("demo")), ("review", meta.get("review"))):
        try:
            path = local_link(target, project, root, artifact=True)
            check_doc(path, root, issues)
        except (OSError, RuntimeError, ValueError) as error:
            issues.append(f"{key}: {error}")
    return meta


def check_catalog(root, directories, metadata, problems):
    directory = root / "_lab" / "catalog"
    rows = read_json(directory / "projects.json", root, list)
    if any(not isinstance(row, dict) for row in rows):
        raise ValueError("catalog projects.json contains a non-object row")
    lines = file_content(directory / "README.md", root).read_text(encoding="utf-8").splitlines()
    valid_ids = {f"{BATCH}-{slot}" for slot in SLOTS}
    for row in rows:
        if row.get("batch_id") == BATCH and row.get("project_id") not in valid_ids:
            problems["batch"].append(f"catalog unexpected project_id {row.get('project_id')!r}")
    for slot, name in directories.items():
        project_id = f"{BATCH}-{slot}"
        found = [row for row in rows if row.get("path") == name or row.get("project_id") == project_id]
        if len(found) != 1:
            problems[slot].append(f"catalog expected one matching entry, found {len(found)}")
            continue
        meta = metadata.get(slot)
        if not meta:
            continue
        record = found[0]
        source = f"{name}/project.json"
        expected = {key: meta.get(key) for key in ("category", "version", "status", "run", "review", "demo")}
        expected.update(path=name, project_id=project_id, batch_id=BATCH, source=source,
                        source_sha256=hashlib.sha256(file_content(root / source, root).read_bytes()).hexdigest(),
                        title=meta.get("title") or meta.get("name") or name,
                        summary=meta.get("core_mechanism") or meta.get("summary") or "")
        keywords = [term.strip() for term in (meta.get("keywords") or []) if isinstance(term, str) and term.strip()]
        if keywords:
            expected["keywords"] = keywords
        for key, value in expected.items():
            if record.get(key) != value:
                problems[slot].append(f"catalog stale or incorrect {key}")
        prefix = "../../" + quote(name) + "/"
        entries = [line for line in lines if f"]({prefix})" in line]
        if len(entries) != 1:
            problems[slot].append(f"catalog README expected one project link, found {len(entries)}")
            continue
        links = set(markdown_targets(entries[0]))
        for key in ("review", "demo"):
            value = meta.get(key)
            href = prefix + quote(value) if isinstance(value, str) else None
            if href not in links:
                problems[slot].append(f"catalog README missing {key} link")
                continue
            try:
                local_link(href, directory, root, artifact=True)
            except (OSError, RuntimeError, ValueError) as error:
                problems[slot].append(f"catalog README {key} link: {error}")


def main():
    parser = argparse.ArgumentParser(description=__doc__, epilog=(
        "Reports missing and invalid files while work is in progress. Exit 0 means all requested "
        "local structure checks passed; exit 1 means gaps remain. Commands and remote state are not tested."
    ))
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[3], help="repository checkout")
    parser.add_argument("--catalog", action="store_true", help="also check actual entries in _lab/catalog/{projects.json,README.md}")
    args = parser.parse_args()
    root = args.root.resolve()
    briefs = root / "_lab" / "batches" / BATCH / "briefs"
    problems = defaultdict(list)
    directories, metadata = {}, {}
    owners = defaultdict(list)
    try:
        contained(briefs, root)
        for path in sorted(briefs.glob("*.json")):
            if path.stem not in SLOTS:
                problems["batch"].append(f"unexpected brief {path.name}")
        for slot in SLOTS:
            try:
                brief = read_json(briefs / f"{slot}.json", root, dict)
                if brief.get("slot") != slot:
                    problems[slot].append(f"brief slot should be {slot}")
                name = brief.get("directory")
                if not isinstance(name, str) or not name.strip() or name.startswith(".") or Path(name).name != name:
                    raise ValueError(f"invalid brief directory {name!r}")
                directories[slot] = name
                project = contained(root / name, root)
                owners[project].append(slot)
                metadata[slot] = check_project(slot, brief, project, root, problems[slot])
            except (OSError, RuntimeError, ValueError) as error:
                problems[slot].append(str(error))
        for project, slots in owners.items():
            if len(slots) > 1:
                for slot in slots:
                    problems[slot].append(f"duplicate project directory {project.name} shared by {', '.join(slots)}")
        if args.catalog:
            check_catalog(root, directories, metadata, problems)
    except (OSError, RuntimeError, ValueError) as error:
        problems["batch"].append(str(error))
    for slot in SLOTS:
        issues = problems[slot]
        print(f"{slot} {'INCOMPLETE' if issues else 'PASS'} {directories.get(slot, '')}")
        for issue in issues:
            print("  " + issue)
    for issue in problems["batch"]:
        print(f"BATCH INCOMPLETE {issue}")
    passed = sum(not problems[slot] for slot in SLOTS)
    print(f"{passed}/{len(SLOTS)} slots passed local file checks; {len(problems['batch'])} batch-level issues")
    return int(any(problems.values()))


if __name__ == "__main__":
    raise SystemExit(main())
