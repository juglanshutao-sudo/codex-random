"""Author printable word ladders from a self-contained project file."""
import argparse
from contextlib import contextmanager
import json
import os
from pathlib import Path
import re
import sys
import tempfile

from graph import solve, suggest_single_block
from sheets import render


FIELDS = {"format", "title", "start", "end", "words", "blocked"}


def clean_word(value):
    if not isinstance(value, str) or not re.fullmatch("[A-Za-z]+", value.strip()):
        raise ValueError(f"expected an ASCII letter word, got {value!r}")
    return value.strip().upper()


def word_list(values, field):
    if not isinstance(values, list):
        raise ValueError(f"{field} must be a list")
    return sorted(set(map(clean_word, values)))


def validate(project):
    if not isinstance(project, dict) or set(project) != FIELDS or project["format"] != "ladder-atelier/1":
        raise ValueError("invalid project format or fields (expected ladder-atelier/1)")
    title = project["title"]
    if not isinstance(title, str) or not title.strip():
        raise ValueError("supply a nonempty title")
    words = word_list(project["words"], "words")
    blocked = word_list(project["blocked"], "blocked")
    unknown = sorted(set(blocked) - set(words))
    if unknown:
        raise ValueError("unknown blocked words: " + ", ".join(unknown))
    start, end = map(clean_word, (project["start"], project["end"]))
    if start == end or len(start) != len(end):
        raise ValueError("endpoints must be distinct and of equal length")
    if any(w not in words or w in blocked for w in (start, end)):
        raise ValueError("both endpoints must be unblocked dictionary words")
    return dict(format=project["format"], title=title.strip(), start=start, end=end,
                words=words, blocked=blocked)


def load_dictionary(path):
    words = []
    for number, line in enumerate(path.read_text(encoding="utf-8-sig").splitlines(), 1):
        if line.strip() and not line.lstrip().startswith("#"):
            try:
                words.append(clean_word(line))
            except ValueError as error:
                raise ValueError(f"{path}:{number}: {error}") from error
    return words


def load(path):
    return validate(json.loads(path.read_text(encoding="utf-8-sig")))


def save(path, project, new):
    # Stage in the same directory; a failed write cannot truncate a working copy.
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as temporary:
        draft = Path(temporary.name)
    try:
        draft.write_text(json.dumps(project, ensure_ascii=False, indent=2) + "\n", encoding="utf8")
        if new:
            os.link(draft, path)
        else:
            os.replace(draft, path)
    finally:
        draft.unlink(missing_ok=True)


@contextmanager
def editing(path):
    # Serialize participating CLI editors without replacing the inode being locked.
    lock = path.with_name(path.name + ".editing")
    try:
        with lock.open("x", encoding="utf8") as marker:
            marker.write(str(os.getpid()))
    except FileExistsError as error:
        raise ValueError(f"project in use (edit marker {lock})") from error
    try:
        yield
    finally:
        lock.unlink()


def analyze(project):
    return solve(project["words"], project["start"], project["end"], project["blocked"])


def export(project, output, unique_only):
    result = analyze(project)
    if result["count"] == 0:
        raise ValueError("no route connects these endpoints")
    if unique_only and result["count"] != 1:
        raise ValueError(f"expected one shortest route, found {result['count']}")
    if output.exists():
        raise ValueError(f"output already exists: {output}")
    # Publish the two sheets together, only once both have been written.
    with tempfile.TemporaryDirectory(dir=output.parent) as temporary:
        folder = Path(temporary) / "sheets"
        folder.mkdir()
        for answer, name in [(False, "puzzle.html"), (True, "answer.html")]:
            (folder / name).write_text(render(project, result, answer), encoding="utf8")
        folder.rename(output)


def arguments():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="mode", required=True)
    for mode, help_text in [("new", "create a project"), ("edit", "change a saved project"),
                            ("check", "print shortest-route diagnostics as JSON"),
                            ("suggest", "find every one-word block that yields a unique shortest route"),
                            ("export", "publish the puzzle and answer HTML")]:
        sub = modes.add_parser(mode, help=help_text)
        sub.add_argument("project", type=Path)
        if mode in ("new", "edit"):
            creating = mode == "new"
            sub.add_argument("--dict", dest="dictionary", type=Path, required=creating,
                             help="UTF-8 word list, one word per line")
            sub.add_argument("--start", required=creating)
            sub.add_argument("--end", required=creating)
            sub.add_argument("--title", default="Word ladder" if creating else None)
            sub.add_argument("--block", action="append", default=[], metavar="WORD")
            if not creating:
                sub.add_argument("--allow", action="append", default=[], metavar="WORD")
        if mode == "suggest":
            sub.add_argument("--max-checks", type=int, default=200,
                             help="maximum number of candidate deletions to check (default: 200)")
        if mode == "export":
            sub.add_argument("output", type=Path, help="new output directory")
            sub.add_argument("--unique-only", action="store_true")
    return parser, parser.parse_args()


def update(project, args):
    for field in ("start", "end", "title"):
        value = getattr(args, field)
        if value is not None:
            project[field] = value
    if args.dictionary is not None:
        project["words"] = load_dictionary(args.dictionary)
    block = set(map(clean_word, args.block))
    allow = set(map(clean_word, getattr(args, "allow", [])))
    if allow & block:
        raise ValueError("a word cannot be both blocked and allowed in one edit")
    if allow - set(project["blocked"]):
        raise ValueError("--allow requires a currently blocked word")
    project["blocked"] = list((set(project["blocked"]) | block) - allow)
    return validate(project)


def main():
    parser, args = arguments()
    try:
        if args.mode == "new":
            project = update({"format": "ladder-atelier/1", "blocked": []}, args)
            save(args.project, project, new=True)
        elif args.mode == "edit":
            with editing(args.project):
                project = update(load(args.project), args)
                save(args.project, project, new=False)
        elif args.mode == "check":
            print(json.dumps(analyze(load(args.project)), indent=2))
        elif args.mode == "suggest":
            project = load(args.project)
            result = suggest_single_block(project["words"], project["start"], project["end"],
                                          project["blocked"], args.max_checks)
            print(json.dumps(result, indent=2))
        else:
            export(load(args.project), args.output, args.unique_only)
    except (ValueError, OSError) as error:
        parser.exit(2, f"ladder: {error}\n")


if __name__ == "__main__":
    main()
