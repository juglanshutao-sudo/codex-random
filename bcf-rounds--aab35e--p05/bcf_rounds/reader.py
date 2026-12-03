"""Read the meeting-relevant fields from BCF-XML 3.0 archives."""
from __future__ import annotations

import hashlib
import re
import xml.etree.ElementTree as ET
import zipfile
import zlib
from pathlib import Path


class PackageError(ValueError):
    """A package cannot be compared unambiguously."""


GUID = re.compile(r"[a-fA-F0-9]{8}(?:-[a-fA-F0-9]{4}){3}-[a-fA-F0-9]{12}")
XML_LIMIT = 16 * 1024 * 1024
FILE_LIMIT = 256 * 1024 * 1024


def identifier(node, location):
    value = node.get("Guid", "")
    if not GUID.fullmatch(value):
        raise PackageError(f"{location}: invalid Guid {value!r}")
    return value.lower()


def element_text(parent, name):
    node = parent.find(name)
    return node.text if node is not None else None


def insert_unique(index, locations, key, value, location, label):
    if key in locations:
        raise PackageError(f"duplicate {label} GUID {key}: {locations[key]} and {location}")
    locations[key] = location
    index[key] = value


def xml_member(archive, member, expected):
    try:
        info = archive.getinfo(member)
    except KeyError as exc:
        raise PackageError(f"missing {member}") from exc
    if info.file_size > XML_LIMIT:
        raise PackageError(f"{member}: XML exceeds 16 MiB")
    try:
        root = ET.fromstring(archive.read(member))
    except (ET.ParseError, LookupError) as exc:
        raise PackageError(f"{member}: invalid XML ({exc})") from exc
    for node in root.iter():
        node.tag = node.tag.rsplit("}", 1)[-1]
    if root.tag != expected:
        raise PackageError(f"{member}: expected {expected}, found {root.tag}")
    return root


class PackageReader:
    def __init__(self, archive):
        self.archive = archive
        self.names = set()
        for info in archive.infolist():
            if info.filename in self.names:
                raise PackageError(f"duplicate ZIP member {info.filename!r}")
            self.names.add(info.filename)
        self.hashes = {}
        self.comment_locations = {}
        self.view_locations = {}

    def asset(self, directory, name, location):
        if name is None:
            return None
        parts = name.split("/")
        if any(p in ("", ".", "..") for p in parts) or "\\" in name or ":" in name:
            raise PackageError(f"{location}: invalid relative file reference {name!r}")
        path = f"{directory}/{name}"
        result = {"name": name, "path": path, "state": "missing"}
        if path in self.names:
            if path not in self.hashes:
                info = self.archive.getinfo(path)
                if info.file_size > FILE_LIMIT:
                    raise PackageError(f"{path}: referenced file exceeds 256 MiB")
                digest = hashlib.sha256()
                with self.archive.open(info) as stream:
                    for chunk in iter(lambda: stream.read(131072), b""):
                        digest.update(chunk)
                self.hashes[path] = digest.hexdigest()
            result.update(state="present", sha256=self.hashes[path])
        return result

    def topic(self, member, node):
        fields = {
            "title": element_text(node, "Title"),
            "owner": element_text(node, "AssignedTo"),
            "status": node.get("TopicStatus"),
        }
        for name in ("title", "status"):
            if not (fields[name] or "").strip():
                raise PackageError(f"{member}: missing topic {name}")
        comments = {}
        for i, item in enumerate(node.findall("Comments/Comment"), 1):
            loc = f"{member}#Comments/Comment[{i}]"
            key = identifier(item, loc)
            view = item.find("Viewpoint")
            value = {
                "text": element_text(item, "Comment"),
                "author": element_text(item, "Author"),
                "date": element_text(item, "Date"),
                "modified_author": element_text(item, "ModifiedAuthor"),
                "modified_date": element_text(item, "ModifiedDate"),
                "viewpoint_guid": identifier(view, loc + "/Viewpoint") if view is not None else None,
            }
            insert_unique(comments, self.comment_locations, key, value, loc, "comment")
        views = {}
        for i, item in enumerate(node.findall("Viewpoints/ViewPoint"), 1):
            loc = f"{member}#Viewpoints/ViewPoint[{i}]"
            key = identifier(item, loc)
            directory = member.split("/")[0]
            files = {role.lower(): self.asset(directory, element_text(item, role), loc)
                     for role in ("Viewpoint", "Snapshot")}
            insert_unique(views, self.view_locations, key, files, loc, "viewpoint")
        return dict(fields, markup=member, comments=comments, viewpoints=views)

    def topics(self):
        version = xml_member(self.archive, "bcf.version", "Version").get("VersionId")
        if version != "3.0":
            raise PackageError(f"unsupported BCF version {version!r}; expected '3.0'")
        # Inspect the basename before validating its position. Otherwise a
        # misplaced markup can silently turn a damaged export into an empty one.
        members = sorted(p for p in self.names
                         if p.replace("\\", "/").rstrip("/").rsplit("/", 1)[-1].casefold() == "markup.bcf")
        topics = {}
        locations = {}
        for member in members:
            directory, _, filename = member.partition("/")
            if (not directory or directory in (".", "..") or "\\" in directory or ":" in directory
                    or filename != "markup.bcf"):
                raise PackageError(f"expected topic-folder/markup.bcf, found {member!r}")
            # Test the topic identity before parsing its children, so copying an
            # entire folder reports the repeated topic and both source paths.
            root = xml_member(self.archive, member, "Markup")
            nodes = root.findall("Topic")
            if len(nodes) != 1:
                raise PackageError(f"{member}: expected one Topic, found {len(nodes)}")
            guid = identifier(nodes[0], member)
            if guid in locations:
                raise PackageError(f"duplicate topic GUID {guid}: {locations[guid]} and {member}")
            topics[guid] = self.topic(member, nodes[0])
            locations[guid] = member
        return topics


def load_package(path):
    try:
        with zipfile.ZipFile(path) as archive:
            return PackageReader(archive).topics()
    except (OSError, ValueError, zipfile.BadZipFile, zlib.error, RuntimeError, EOFError) as exc:
        raise PackageError(f"{Path(path)}: {exc}") from exc
