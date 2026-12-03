"""Resolve capsule URLs against the explicit publication map without filesystem access."""
from dataclasses import dataclass
import posixpath
import re
import unicodedata
from urllib.parse import quote, unquote, urlsplit


class FolioError(ValueError):
    pass


@dataclass
class Target:
    output: str
    anchors: set[str]


def _host(parts):
    if not parts.hostname or parts.username is not None or parts.password is not None:
        raise FolioError("expected a hostname without user information")
    try:
        return parts.hostname.lower(), 1965 if parts.port is None else parts.port
    except ValueError as error:
        raise FolioError("invalid Gemini port") from error


def read_origin(value):
    try:
        url = urlsplit(value)
        if url.scheme != "gemini" or url.path not in {"", "/"} or url.query or url.fragment:
            raise FolioError("origin must have the form gemini://host[:port]")
        return _host(url)
    except ValueError as error:
        raise FolioError(f"invalid origin: {error}") from error


def _decode(value):
    if re.search(r"%(?![0-9a-fA-F]{2})", value):
        raise FolioError("malformed percent encoding")
    try:
        decoded = unquote(value, errors="strict")
    except UnicodeDecodeError as error:
        raise FolioError("URL must encode UTF-8") from error
    if any(ord(c) < 32 or ord(c) == 127 for c in decoded):
        raise FolioError("URL contains a control character")
    return decoded


def resolve(raw, source, origin, catalog):
    if any(c.isspace() or ord(c) < 32 for c in raw) or "\\" in raw:
        raise FolioError("invalid whitespace or backslash in URL")
    try:
        parts = urlsplit(raw)
    except ValueError as error:
        raise FolioError("malformed URL") from error
    if parts.scheme in {"http", "https", "gopher", "mailto"}:
        if parts.scheme != "mailto":
            if not parts.hostname:
                raise FolioError("external URL has no host")
            try:
                port = parts.port   # urllib validates port digits and range on access.
            except ValueError as error:
                raise FolioError("invalid external URL port") from error
        return raw
    if parts.scheme and parts.scheme != "gemini":
        raise FolioError(f"unsupported URL scheme {parts.scheme!r}")
    if parts.scheme or parts.netloc:
        if _host(parts) != origin:
            return raw if parts.scheme else "gemini:" + raw
    if parts.query or "?" in raw.split("#")[0]:
        raise FolioError("a local chapter cannot represent a Gemini query")
    if re.search(r"%(?:2f|5c)", parts.path, re.I):
        raise FolioError("encoded path separators are ambiguous")
    path = _decode(parts.path)
    if parts.netloc and not path:
        path = "/"
    if path:
        if not path.startswith("/"):
            path = posixpath.join(posixpath.dirname("/" + source), path)
        directory = path.endswith(("/", "/.", "/.."))
        path = posixpath.normpath("/" + path.lstrip("/")).lstrip("/")
        if directory:
            path = posixpath.join(path, "index.gmi")
    else:
        path = source
    if path not in catalog:
        raise FolioError(f"chapter {path!r} is absent from the manifest")
    dest = catalog[path]
    fragment = _decode(parts.fragment)
    if fragment and fragment not in dest.anchors:
        fragment = unicodedata.normalize("NFC", fragment.casefold())
    if fragment and fragment not in dest.anchors:
        raise FolioError(f"heading #{fragment} does not exist in {path!r}")
    return dest.output + ("#" + quote(fragment, safe="-._~") if fragment else "")
