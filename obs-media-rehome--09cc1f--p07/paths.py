"""Resolve OBS path strings using the old OS's comparison rules."""
from collections import defaultdict
import os
from pathlib import Path, PurePosixPath, PureWindowsPath
import re


def old_path(value):
    windows = bool(re.match(r"^[A-Za-z]:", value) or value.startswith(("\\\\", "//"))
                   or ("\\" in value and not value.startswith("/")))
    return PureWindowsPath(value) if windows else PurePosixPath(value)


def parts(path):
    components = path.parts[1:] if path.anchor else path.parts
    if isinstance(path, PureWindowsPath):
        return tuple(part.casefold() for part in components)
    return components


def in_roots(path, roots):
    return any(path.is_relative_to(root) for root in roots)


class Inventory:
    def __init__(self, roots):
        self.roots = tuple(dict.fromkeys(Path(root).resolve(strict=True) for root in roots))
        self.exact = defaultdict(set)
        self.folded = defaultdict(set)
        for root in self.roots:
            if not root.is_dir():
                raise ValueError(f"媒体根目录不存在或不是目录: {root}")
            for directory, _, files in os.walk(root, onerror=self._fail):
                for filename in files:
                    entry = Path(directory) / filename
                    if entry.is_file() and in_roots(entry.resolve(), self.roots):
                        self.exact[filename].add(entry)
                        self.folded[filename.casefold()].add(entry)

    @staticmethod
    def _fail(error):
        raise error

    def verified(self, path):
        return path.is_file() and in_roots(path.resolve(), self.roots)

    def candidates(self, old):
        """Score trailing directory components including the complete file name."""
        wanted = parts(old)
        if not wanted:
            return 0, []
        windows = isinstance(old, PureWindowsPath)
        pool = (self.folded if windows else self.exact).get(wanted[-1], set())
        best = 0
        winners = []
        for candidate in sorted(pool):
            # Compare the whole destination, including the selected root's name.
            actual = candidate.parts[1:]
            if windows:
                actual = tuple(part.casefold() for part in actual)
            score = 0
            for a, b in zip(reversed(wanted), reversed(actual)):
                if a != b:
                    break
                score += 1
            if score > best:
                best, winners = score, []
            if score == best:
                winners.append(candidate)
        return best, winners


def mapped_target(old, mappings):
    matches = [(prefix, target) for prefix, target in mappings
               if type(old) is type(prefix) and old.is_relative_to(prefix)]
    if not matches:
        return None
    prefix, target = max(matches, key=lambda item: len(item[0].parts))
    return target.joinpath(*old.relative_to(prefix).parts)
