"""Scan the licensed source text for each query, independently of the index builder."""
import argparse
import itertools
import json
import unicodedata
from pathlib import Path
from xml.dom.minidom import parse

HERE = Path(__file__).resolve().parent
INPUTS = HERE / "inputs"


def word_set(text):
    text = unicodedata.normalize("NFC", unicodedata.normalize("NFC", text).casefold())
    # Unicode General_Category L is Python's definition of an alphabetic code point.
    groups = itertools.groupby(text, key=lambda char: unicodedata.category(char).startswith("L"))
    return {"".join(chars) for is_letter, chars in groups if is_letter}


def raw_documents():
    fields = {}
    with parse(str(INPUTS / "upstream/fr.xml")) as xml:
        container, = xml.getElementsByTagName("annotations")
        for row in container.childNodes:
            if row.nodeType != row.ELEMENT_NODE or row.tagName != "annotation":
                continue
            if row.hasAttribute("alt") or row.getAttribute("type") not in ("", "tts"):
                continue
            value = "".join(node.data for node in row.childNodes
                            if node.nodeType in (node.TEXT_NODE, node.CDATA_SECTION_NODE)).strip()
            if value and value != "↑↑↑":
                fields.setdefault(row.getAttribute("cp"), []).append(value)
    return [{"id": i, "key": key, "text": " ".join(values)}
            for i, (key, values) in enumerate(fields.items())]


def scan():
    docs = raw_documents()
    with (INPUTS / "docs.jsonl").open(encoding="utf-8") as frozen:
        if docs != [json.loads(row) for row in frozen]:
            raise ValueError("docID, order, key or text differs from the licensed XML")
    words = [word_set(doc["text"]) for doc in docs]
    if sorted(set().union(*words)) != json.loads((INPUTS / "vocabulary.json").read_bytes()):
        raise ValueError("vocabulary differs from raw-source scan")
    answers = {}
    for query in json.loads((INPUTS / "queries.json").read_bytes()):
        terms = set(query["terms"])
        if len(terms) != {"term": 1, "and": 2}[query["family"]]:
            raise ValueError(f"unexpected operand count in {query['id']}")
        answers[query["id"]] = [doc["id"] for doc, tokens in zip(docs, words) if terms <= tokens]
    return (json.dumps(answers, indent=2, ensure_ascii=False) + "\n").encode("utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--write", type=Path, metavar="FILE")
    action.add_argument("--check", type=Path, metavar="FILE")
    args = parser.parse_args()
    answer = scan()
    if args.write:
        with args.write.open("xb") as output:
            output.write(answer)
    elif args.check.read_bytes() != answer:
        parser.exit(1, "exact docID lists differ from source scan\n")
    print(f"{len(json.loads(answer))} ordered answer lists verified against raw CLDR XML")
