"""Explicit retention constraints; these never add model or real-time edges."""
from hashlib import sha256
from pathlib import Path
from .history import HistoryError, canonical, loads, snapshot_json

FORMAT = "history-witness-dependencies/v1"
MAX_DEPENDENCY_BYTES = 2 * 1024 * 1024
MAX_EDGES = 20000


class DependencyGraph:
    """B requires A means retaining B requires retaining A.

    Cycles are allowed: they describe inseparable retention groups, not claimed
    time ordering. Removing A removes its transitive dependents. No value-based
    read-from inference is performed.
    """
    def __init__(self, history, document):
        data = snapshot_json(document)
        if type(data) is not dict or set(data) - {"format", "history_sha256", "requires", "description"}:
            raise HistoryError("dependency declaration must contain format, history_sha256 and requires only (optional description)")
        if not all(k in data for k in ("format", "history_sha256", "requires")):
            raise HistoryError("dependency declaration is missing required fields")
        if data["format"] != FORMAT:
            raise HistoryError(f"dependency format must be {FORMAT}")
        if data["history_sha256"] != history.digest:
            raise HistoryError("dependency declaration belongs to a different history")
        if "description" in data and type(data["description"]) is not str:
            raise HistoryError("dependency description must be a string")
        mapping = data["requires"]
        if type(mapping) is not dict:
            raise HistoryError("requires must be an object mapping operation IDs to ID arrays")
        self._history = history
        self.ids = tuple(op.id for op in history.operations)
        known = set(self.ids)
        requires = {oid: frozenset() for oid in self.ids}
        count = 0
        for dependent, prerequisites in mapping.items():
            if dependent not in known:
                raise HistoryError(f"dependency names unknown operation {dependent!r}")
            if type(prerequisites) is not list or any(type(x) is not str for x in prerequisites):
                raise HistoryError(f"requires[{dependent!r}] must be an array of operation ID strings")
            if len(set(prerequisites)) != len(prerequisites):
                raise HistoryError(f"duplicate dependency for {dependent!r}")
            if dependent in prerequisites:
                raise HistoryError(f"self dependency is not permitted for {dependent!r}")
            missing = set(prerequisites) - known
            if missing:
                raise HistoryError(f"unknown prerequisite IDs: {', '.join(sorted(missing))}")
            count += len(prerequisites)
            if count > MAX_EDGES:
                raise HistoryError(f"dependency declarations are limited to {MAX_EDGES} edges")
            requires[dependent] = frozenset(prerequisites)
        reverse = {oid: set() for oid in self.ids}
        for dependent, parents in requires.items():
            for prerequisite in parents:
                reverse[prerequisite].add(dependent)
        self._requires = requires
        self._dependents = {oid: frozenset(values) for oid, values in reverse.items()}
        self._document = {"format": FORMAT, "history_sha256": history.digest,
                          "requires": {oid: sorted(requires[oid]) for oid in sorted(known) if requires[oid]}}
        if "description" in data:
            self._document["description"] = data["description"]

    @property
    def document(self):
        return snapshot_json(self._document)

    @property
    def digest(self):
        return sha256(canonical(self._document).encode("utf-8")).hexdigest()

    def require_closed(self, retained):
        retained = set(retained)
        if retained - set(self.ids):
            raise HistoryError("retained subset contains unknown operation IDs")
        for dependent in retained:
            missing = self._requires[dependent] - retained
            if missing:
                raise HistoryError(f"retained operation {dependent!r} is missing declared prerequisites {sorted(missing)}")

    def removal(self, root, retained, checkpoint=None):
        """Least removal closure containing root, within a closed retained set."""
        retained = set(retained)
        self.require_closed(retained)
        if root not in retained:
            raise HistoryError(f"removal root {root!r} is not retained")
        removed, todo = {root}, [root]
        while todo:
            if checkpoint:
                checkpoint()
            current = todo.pop()
            for dependent in self._dependents[current] & retained:
                if dependent not in removed:
                    removed.add(dependent)
                    todo.append(dependent)
        return removed

    def project(self, reduced):
        retained = {op.id for op in reduced.operations}
        self.require_closed(retained)
        if self._history.subset(retained).digest != reduced.digest:
            raise HistoryError("projected dependencies require an unchanged original subhistory")
        data = {"format": FORMAT, "history_sha256": reduced.digest,
                "requires": {oid: sorted(self._requires[oid]) for oid in sorted(retained) if self._requires[oid]}}
        if "description" in self._document:
            data["description"] = self._document["description"]
        return data


def read_dependencies(path):
    with Path(path).open("rb") as stream:
        data = stream.read(MAX_DEPENDENCY_BYTES + 1)
    if len(data) > MAX_DEPENDENCY_BYTES:
        raise HistoryError("dependency document exceeds 2 MiB")
    try:
        return loads(data.decode("utf-8"))
    except (ValueError, UnicodeError, RecursionError) as exc:
        raise HistoryError(f"invalid dependency JSON: {exc}") from exc
