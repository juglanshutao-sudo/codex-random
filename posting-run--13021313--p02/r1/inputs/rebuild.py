#!/usr/bin/env python3
"""Rebuild pinned offline CLDR inputs from official source bytes and a fixed query plan."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
import unicodedata
from xml.etree import ElementTree


HERE = Path(__file__).resolve().parent
COMMIT = "2ef784e3a4168bc2a43cd1b5b9839b6636f5899c"
TAG = "release-47"
TAG_OBJECT = "adbaf76bf62572cbfe2044564c40ed44beb00f8a"
RAW = f"https://raw.githubusercontent.com/unicode-org/cldr/{COMMIT}/"
PINS = {
    "upstream/fr.xml": "1c8215d15275a38197af51198a10a0ce84942da003700885f6f0a8bddb0b8641",
    "upstream/LICENSE": "b4c0ae8ef04f7059f96ce5bbe0467f9fe6f6d81bbe13517701dfeb961fb4d0b6",
    "query-plan.json": "3a2a3080fe11603d13f66a6526632f5fd0376a8b17cb19ca357c72598de2c777",
}
EXPECTED_UNICODE = "15.0.0"


def tokens(text):
    folded = unicodedata.normalize("NFC", unicodedata.normalize("NFC", text).casefold())
    word = []
    for char in folded:
        if char.isalpha():
            word.append(char)
        elif word:
            yield "".join(word)
            word.clear()
    if word:
        yield "".join(word)


def json_bytes(obj):
    return (json.dumps(obj, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


def lines_bytes(records):
    return "".join(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n"
                   for row in records).encode("utf-8")


def fingerprint(data):
    return {"bytes": len(data), "sha256": sha256(data).hexdigest()}


def load_source():
    checked = {}
    for path, expected in PINS.items():
        data = (HERE / path).read_bytes()
        if fingerprint(data)["sha256"] != expected:
            raise ValueError(f"pinned input changed: {path}")
        checked[path] = data
    return checked


def extract(raw):
    fields = {}
    names = {}
    root = ElementTree.fromstring(raw)
    if root.tag != "ldml" or root.find("./identity/language").get("type") != "fr":
        raise ValueError("expected French LDML annotations")
    count = 0
    for elem in root.findall("./annotations/annotation"):
        field = elem.get("type")
        if "alt" in elem.attrib or field not in (None, "tts"):
            continue
        value = "".join(elem.itertext()).strip()
        if not value or value == "↑↑↑":
            continue
        key = elem.attrib["cp"]
        fields.setdefault(key, []).append(value)
        if field == "tts":
            if key in names:
                raise ValueError(f"ambiguous short name for {key!r}")
            names[key] = value
        count += 1
    docs = [{"id": i, "key": key, "text": " ".join(values)}
            for i, (key, values) in enumerate(fields.items())]
    return docs, names, count


def make_queries(plan, docs, names):
    ids = {d["key"]: d["id"] for d in docs}
    no_vs = str.maketrans({"\ufe0e": None, "\ufe0f": None})
    by_glyph = {}
    for key in ids:
        by_glyph.setdefault(key.translate(no_vs), []).append(key)
    stop = set(plan["stopwords_for_and_selection"])
    queries = []
    for family in ("term", "and"):
        for i, (glyph, intent) in enumerate(plan[family], start=1):
            matches = by_glyph.get(glyph.translate(no_vs), [])
            if len(matches) != 1:
                raise ValueError(f"no unique original glyph for {glyph!r}: {matches!r}")
            key = matches[0]
            phrase = names[key]
            parts = list(tokens(phrase))
            if family == "term":
                terms = parts[:1]
            else:
                content = [word for word in parts if word not in stop]
                if not content or not any(word != content[0] for word in content):
                    raise ValueError(f"expected two distinct content words in {phrase!r}")
                last = next(word for word in reversed(content) if word != content[0])
                terms = [content[0], last]
            if len(terms) != (1 if family == "term" else 2):
                raise ValueError(f"wrong arity for {phrase!r}")
            queries.append({"id": f"{family}-{i:02d}", "family": family, "terms": terms,
                            "source": {"key": key, "doc_id": ids[key], "field": "tts",
                                       "raw_query": phrase, "query_text": " ".join(terms),
                                       "intent": intent}})
    return queries


def build():
    if unicodedata.unidata_version != EXPECTED_UNICODE:
        raise ValueError(f"expected Unicode {EXPECTED_UNICODE} character tables, "
                         f"found {unicodedata.unidata_version}; use CPython 3.12")
    base = load_source()
    docs, names, annotations = extract(base["upstream/fr.xml"])
    vocab = set()
    occurrences = 0
    for doc in docs:
        parts = list(tokens(doc["text"]))
        vocab.update(parts)
        occurrences += len(parts)
    plan = json.loads(base["query-plan.json"])
    queries = make_queries(plan, docs, names)
    data = {"docs.jsonl": lines_bytes(docs),
            "vocabulary.json": json_bytes(sorted(vocab)),
            "queries.json": json_bytes(queries)}
    manifest = {
        "format": "posting-run-real-fr-v1", "batch": "FDEEP-13021313-P02-R1",
        "source_repository": "https://github.com/unicode-org/cldr",
        "source_release": TAG, "annotated_tag_object": TAG_OBJECT, "source_commit": COMMIT,
        "upstream_urls": {"upstream/fr.xml": RAW + "common/annotations/fr.xml",
                          "upstream/LICENSE": RAW + "LICENSE"},
        "license": "Unicode-3.0",
        "tokenization": {"unicode_data": EXPECTED_UNICODE, "normalization": "NFC → casefold → NFC",
                         "word": "maximal contiguous run of Python str.isalpha() characters"},
        "document_order": "zero-based IDs by first retained occurrence of the verbatim XML @cp",
        "counts": {"annotations_retained": annotations, "documents": len(docs),
                   "short_names": len(names), "token_occurrences": occurrences,
                   "vocabulary": len(vocab), "queries": len(queries),
                   "term_queries": len(plan["term"]), "and_queries": len(plan["and"])},
        "ordered_id_key_stream": {
            "format": 'UTF-8 compact JSON array [id,key] per line, LF including the last line',
            **fingerprint(lines_bytes(([d["id"], d["key"]] for d in docs)))},
        "files": {p: fingerprint(b) for p, b in {**base, **data}.items()},
    }
    return {**data, "manifest.json": json_bytes(manifest)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument("--check", action="store_true", help="rebuild in memory and compare every generated file")
    modes.add_argument("--write", action="store_true", help="regenerate the four derived files in this folder")
    args = parser.parse_args()
    files = build()
    for name, data in files.items():
        path = HERE / name
        if args.check:
            if not path.is_file() or data != path.read_bytes():
                raise ValueError(f"frozen output differs: {name}")
        else:
            path.write_bytes(data)
        print(f"{sha256(data).hexdigest()}  {name}")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, ElementTree.ParseError) as error:
        sys.exit(str(error))
