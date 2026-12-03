"""Read the local, single-header CSVW Wordlist profile documented in README."""
import csv
import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlsplit, unquote

NS = "http://cldf.clld.org/v1.0/terms.rdf#"
AXES = {
    "language": ("LanguageTable", "languageReference", "glottocode"),
    "concept": ("ParameterTable", "parameterReference", "concepticonReference"),
}


class AuditError(ValueError):
    pass


def sequence(value):
    return value if isinstance(value, list) else [value]


def names(value, where):
    result = sequence(value)
    if not result or not all(isinstance(item, str) and item for item in result):
        raise AuditError(f"{where}: expected one or more column names")
    return tuple(result)


def local_path(root, url):
    if not isinstance(url, str) or not url:
        raise AuditError(f"expected local resource URL, got {url!r}")
    parsed = urlsplit(url)
    path = Path(unquote(parsed.path))
    resolved = (root / path).resolve()
    if parsed.scheme or parsed.netloc or parsed.query or parsed.fragment or path.is_absolute() or not resolved.is_relative_to(root):
        raise AuditError(f"resource must be relative to the metadata directory: {url}")
    return resolved


def declared_input_paths(metadata_path, meta):
    """Collect local source paths even for tables outside the comparison."""
    result = {metadata_path}

    def remember(value):
        for item in sequence(value):
            if isinstance(item, dict):
                item = item.get("@id")
            if not isinstance(item, str) or not item:
                continue
            uri = urlsplit(item)
            if uri.scheme not in ("", "file") or uri.netloc not in ("", "localhost") or not uri.path:
                continue
            result.add((metadata_path.parent / unquote(uri.path)).resolve())

    for descriptor in [meta, *meta["tables"]]:
        for key in ("url", "dc:source", "dialect", "tableSchema"):
            remember(descriptor.get(key))
        schema = descriptor.get("tableSchema", {})
        if isinstance(schema, dict):
            for fk in schema.get("foreignKeys", []):
                reference = fk["reference"]
                remember(reference.get("resource"))
                remember(reference.get("schemaReference"))
    return result


@dataclass
class Row:
    cells: dict
    line: int


class Table:
    def __init__(self, root, meta, spec):
        self.url = spec["url"]
        self.path = local_path(root, self.url)
        self.schema = spec["tableSchema"]
        cols = self.schema["columns"]
        self.columns = {c["name"]: c for c in cols}
        if len(cols) != len(self.columns):
            raise AuditError(f"{self.url}: duplicate metadata column")
        self.properties = {}
        for c in cols:
            uri = c.get("propertyUrl", "")
            if isinstance(uri, str) and uri.startswith(NS):
                prop = uri[len(NS):]
                if prop in self.properties:
                    raise AuditError(f"{self.url}: duplicate property {prop}")
                self.properties[prop] = c["name"]
        self.id = self.column("id")
        self.key = self.check_names(self.schema.get("primaryKey"), "primaryKey")
        self.inherit = {k: obj[k] for obj in (meta, spec, self.schema)
                        for k in ("null", "separator", "default") if k in obj}
        dialect = dict(meta.get("dialect", {}), **spec.get("dialect", {}))
        supported = {"delimiter", "quoteChar", "doubleQuote", "encoding", "header", "headerRowCount",
                     "commentPrefix", "skipBlankRows", "lineTerminators"}
        if (set(dialect) - supported or dialect.get("commentPrefix") not in ("", None)
                or dialect.get("header") is False or dialect.get("headerRowCount", 1) != 1):
            raise AuditError(f"{self.url}: unsupported CSVW dialect {dialect}")
        if any(c.get("virtual") or c.get("suppressOutput") for c in cols):
            raise AuditError(f"{self.url}: virtual or suppressed columns unsupported")
        encoding = dialect.get("encoding", "utf-8")
        if encoding.lower().replace("_", "-") == "utf-8":
            encoding = "utf-8-sig"
        self.rows = {}
        keys = set()
        with self.path.open(encoding=encoding, newline="") as source:
            quote = dialect.get("quoteChar", '"')
            reader = csv.reader(source, delimiter=dialect.get("delimiter", ","), quotechar=quote,
                                doublequote=dialect.get("doubleQuote", True), strict=True,
                                quoting=csv.QUOTE_NONE if quote is None else csv.QUOTE_MINIMAL)
            header = next(reader, [])
            if len(header) != len(set(header)) or set(header) != set(self.columns):
                raise AuditError(f"{self.url}: CSV header must match declared columns without duplicates")
            while True:
                line = reader.line_num + 1
                values = next(reader, None)
                if values is None:
                    break
                if not values and dialect.get("skipBlankRows"):
                    continue
                if len(values) != len(header):
                    raise AuditError(f"{self.url}:{line}: expected {len(header)} fields, found {len(values)}")
                row = Row(dict(zip(header, values)), line)
                ident = self.one(row, self.id)
                key = tuple(self.one(row, c) for c in self.key)
                if ident in self.rows or key in keys:
                    raise AuditError(f"{self.url}:{line}: duplicate #id or primaryKey {key}")
                self.rows[ident] = row
                keys.add(key)

    def check_names(self, value, role):
        cols = names(value, f"{self.url} {role}")
        if set(cols) - self.columns.keys():
            raise AuditError(f"{self.url}: unknown {role} columns {cols}")
        return cols

    def column(self, prop):
        if prop not in self.properties:
            raise AuditError(f"{self.url}: missing CLDF property #{prop}")
        return self.properties[prop]

    def values(self, row, name):
        options = {**self.inherit, **self.columns[name]}
        raw = row.cells[name]
        if raw == "" and options.get("default") is not None:
            raw = str(options["default"])
        null = sequence(options.get("null", ""))
        if raw in null:
            return ()
        sep = options.get("separator")
        parts = raw.split(sep) if sep is not None else [raw]
        if "" in parts or any(v in null for v in parts):
            raise AuditError(f"{self.url}:{row.line}: empty item in {name}")
        return tuple(sorted(set(parts)))

    def one(self, row, column):
        result = self.values(row, column)
        if len(result) != 1:
            raise AuditError(f"{self.url}:{row.line}: {column} needs one key")
        return result[0]


class Link:
    def __init__(self, root, forms, target, prop):
        ref_col = forms.column(prop)
        matches = [f for f in forms.schema.get("foreignKeys", [])
                   if ref_col in names(f["columnReference"], forms.url)]
        if len(matches) != 1:
            raise AuditError(f"{forms.url}: expected one foreign key for #{prop}")
        fk = matches[0]
        ref = fk["reference"]
        if local_path(root, ref["resource"]) != target.path:
            raise AuditError(f"{forms.url}: #{prop} references wrong resource {ref['resource']}")
        self.source = forms.check_names(fk["columnReference"], "foreign key")
        dest = target.check_names(ref["columnReference"], "reference")
        if len(dest) != len(self.source):
            raise AuditError(f"{forms.url}: foreign-key arity mismatch for #{prop}")
        self.destination = dest
        self.index = {}
        for ident, row in target.rows.items():
            key = tuple(target.one(row, col) for col in dest)
            if key in self.index:
                raise AuditError(f"{target.url}:{row.line}: nonunique foreign-key target {key}")
            self.index[key] = ident

    def resolve(self, table, row):
        parts = [table.values(row, col) for col in self.source]
        if len(self.source) == 1:
            keys = [(p,) for p in parts[0]]
        elif all(len(p) == 1 for p in parts):
            keys = [tuple(p[0] for p in parts)]
        elif any(len(p) > 1 for p in parts):
            raise AuditError(f"{table.url}:{row.line}: multivalued composite foreign key unsupported")
        else:
            keys = []
        result = []
        for key in keys:
            if key not in self.index:
                raise AuditError(f"{table.url}:{row.line}: dangling foreign key {key} in {self.source}")
            result.append(self.index[key])
        return tuple(sorted(result))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


class Snapshot:
    def __init__(self, path):
        path = Path(path).resolve()
        meta = json.loads(path.read_text(encoding="utf-8-sig"))
        if meta.get("dc:conformsTo") != NS + "Wordlist":
            raise AuditError(f"{path.name}: expected CLDF Wordlist metadata")
        if "@base" in meta:
            raise AuditError(f"{path.name}: @base unsupported in local profile")
        root = path.parent
        self.tables = {}
        for name in ("FormTable", "LanguageTable", "ParameterTable"):
            match = [s for s in meta["tables"] if s.get("dc:conformsTo") == NS + name]
            if len(match) != 1:
                raise AuditError(f"{path.name}: expected exactly one {name}")
            self.tables[name] = Table(root, meta, match[0])
        self.input_paths = declared_input_paths(path, meta)
        self.maps, self.forms = {}, {}
        forms = self.tables["FormTable"]
        forms.column("form")
        self.links = {}
        for axis, (name, prop, mapping) in AXES.items():
            target = self.tables[name]
            col = target.properties.get(mapping)
            self.maps[axis] = {ident: target.values(row, col) if col else ()
                               for ident, row in target.rows.items()}
            self.links[axis] = Link(root, forms, target, prop)
        for ident, row in forms.rows.items():
            self.forms[ident] = {axis: link.resolve(forms, row) for axis, link in self.links.items()}
        self.provenance = dict(metadata=path.name, metadata_sha256=digest(path), title=meta.get("dc:title"),
                               license=meta.get("dc:license"), derived_from=meta.get("prov:wasDerivedFrom", []),
                               tables={k: dict(resource=t.url, sha256=digest(t.path), rows=len(t.rows))
                                       for k, t in self.tables.items()})
