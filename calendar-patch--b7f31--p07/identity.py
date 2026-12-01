"""Conservative episode identity reconciliation for two ordered RSS snapshots."""
from collections import defaultdict
from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class Episode:
    title: str
    guids: tuple[str, ...] = ()
    enclosures: tuple[str, ...] = ()
    published: str = ""
    issues: tuple[str, ...] = ()
    rejected_enclosures: tuple[str, ...] = ()
    # Aligned with enclosures; values are the publisher's declarations.
    media_attributes: tuple[tuple[str, str], ...] = ()


def keys(episode):
    for kind, values in (("guid", episode.guids), ("enclosure", episode.enclosures)):
        for value in set(values):
            if value:
                yield kind, value


def compare(old, new):
    """Partition all input items using exact, typed identity keys."""
    items = old + new
    split = len(old)
    parent = list(range(len(items)))

    def root(i):
        while i != parent[i]:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    index = defaultdict(list)
    for i, item in enumerate(items):
        for key in keys(item):
            occurrences = index[key]
            if occurrences:
                parent[root(i)] = root(occurrences[0])
            occurrences.append(i)

    components = defaultdict(list)
    for i in range(len(items)):
        components[root(i)].append(i)

    def ref(i):
        return f"old:{i+1}" if i < split else f"new:{i-split+1}"

    groups = []
    for members in components.values():
        left = [i for i in members if i < split]
        right = [i for i in members if i >= split]
        reasons = sorted({issue for i in members for issue in items[i].issues})
        evidence = []
        for kind, value in sorted({k for i in members for k in keys(items[i])}):
            hits = index[kind, value]
            if len(hits) > 1:
                evidence.append({"kind": kind, "value": value, "items": [ref(i) for i in hits]})
        if len(left) > 1 or len(right) > 1:
            reasons.append("competing-identities")
        if any(not any(keys(items[i])) for i in members):
            reasons.append("no-usable-identity")
        missing = {}
        for i in members:
            absent = [name for name, values in (("guid", items[i].guids),
                                                 ("enclosure", items[i].enclosures)) if not values]
            if absent:
                missing[ref(i)] = absent
        basis = "unpaired"
        changed = {}
        if reasons:
            status = "review"
            basis = "unresolved"
        elif not right:
            status = "old-only"
        elif not left:
            status = "new-only"
        else:
            before, after = items[left[0]], items[right[0]]
            basis = "+".join(kind for kind in ("guid", "enclosure")
                             if any(proof["kind"] == kind for proof in evidence))
            changed = {field: [getattr(before, field), getattr(after, field)]
                       for field in ("guids", "enclosures", "title", "published")
                       if getattr(before, field) != getattr(after, field)}
            if (before.enclosures == after.enclosures and len(before.media_attributes) == 1
                    and len(after.media_attributes) == 1):
                for name, first, last in zip(("length", "type"), before.media_attributes[0],
                                              after.media_attributes[0]):
                    if first != last:
                        changed[name] = [first, last]
            if "guids" in changed:
                status = "guid-changed"
            elif "enclosures" in changed:
                status = "media-url-changed"
            elif "length" in changed or "type" in changed:
                status = "media-attributes-changed"
            elif changed:
                status = "metadata-changed"
            else:
                status = "unchanged"
        groups.append({"status": status, "items": [ref(i) for i in members],
                       "match_basis": basis, "missing_identity": missing,
                       "reasons": reasons, "evidence": evidence, "changes": changed})
    inventory = {ref(i): asdict(item) for i, item in enumerate(items)}
    return {"episodes": inventory, "groups": groups}
