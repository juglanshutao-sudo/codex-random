"""Deterministic, GUID-based comparisons between complete parsed snapshots."""
from __future__ import annotations


def asset_key(asset):
    if asset is None:
        return None
    return asset["name"], asset["state"], asset.get("sha256")


def differences(old, new):
    if old is None or new is None:
        yield ("topic_old_only" if new is None else "topic_new_only", None, None, old, new)
        return
    for field in ("title", "owner", "status"):
        if old[field] != new[field]:
            yield "topic_field", None, field, old[field], new[field]
    for key in sorted(old["comments"].keys() | new["comments"].keys()):
        before, after = old["comments"].get(key), new["comments"].get(key)
        if before != after:
            if before is None:
                kind = "comment_new_only"
            elif after is None:
                kind = "comment_old_only"
            else:
                kind = "comment_revised"
            yield kind, key, None, before, after
    for key in sorted(old["viewpoints"].keys() | new["viewpoints"].keys()):
        before, after = old["viewpoints"].get(key), new["viewpoints"].get(key)
        if before is None or after is None:
            kind = "viewpoint_new_only" if before is None else "viewpoint_old_only"
            yield kind, key, None, before, after
            continue
        for field in ("viewpoint", "snapshot"):
            left, right = before[field], after[field]
            if asset_key(left) == asset_key(right):
                continue
            if left is None or right is None or left["name"] != right["name"]:
                kind = "file_reference_changed"
            elif left["state"] != right["state"]:
                kind = "file_availability_changed"
            else:
                kind = "file_content_changed"
            yield kind, key, field, left, right


def findings(topic):
    if topic is None:
        return
    for guid, files in sorted(topic["viewpoints"].items()):
        for field, asset in files.items():
            if asset and asset["state"] == "missing":
                yield "file_missing", guid, field, asset["path"]
    for guid, comment in sorted(topic["comments"].items()):
        link = comment["viewpoint_guid"]
        if link and link not in topic["viewpoints"]:
            yield "comment_viewpoint_unresolved", guid, "viewpoint_guid", link


def compare(old, new, *, old_label="old", new_label="new", owner=None):
    changes = []
    issues = []
    topics = {}
    selected = 0
    for guid in sorted(old.keys() | new.keys()):
        before, after = old.get(guid), new.get(guid)
        if owner is not None and not any(
            item and item["owner"] is not None and item["owner"].casefold() == owner.casefold()
            for item in (before, after)
        ):
            continue
        selected += 1
        origin = {
            "topic_guid": guid,
            "old_markup": before["markup"] if before else None,
            "new_markup": after["markup"] if after else None,
        }
        active = False
        for kind, entity, field, left, right in differences(before, after):
            changes.append(dict(origin, kind=kind, entity_guid=entity, field=field, old=left, new=right))
            active = True
        for side, topic in (("old", before), ("new", after)):
            for kind, entity, field, value in findings(topic):
                issues.append(dict(origin, side=side, kind=kind, entity_guid=entity, field=field, value=value))
                active = True
        if active:
            topics[guid] = {
                side: {k: topic[k] for k in ("title", "owner", "status", "markup")} if topic else None
                for side, topic in (("old", before), ("new", after))
            }
    return {
        "format_version": 1, "old_package": old_label, "new_package": new_label,
        "owner_filter": owner, "old_topic_count": len(old), "new_topic_count": len(new),
        "selected_topic_count": selected, "topics": topics, "changes": changes, "findings": issues,
    }
