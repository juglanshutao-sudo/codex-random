"""Editable, source-bound TSV worksheet and POS-annotated CoNLL-U export."""
import csv
import io

from engine import UPOS, digest, predict

FIELDS = ("sentence", "token", "form", "suggested", "reviewed", "runner_up",
          "margin", "vocabulary", "feature_deltas")


def tokenize(text):
    sentences = [line.split() for line in text.splitlines() if line.strip()]
    if not sentences:
        raise ValueError("empty input: provide one whitespace-tokenized sentence per line")
    if any(not word.isprintable() for sent in sentences for word in sent):
        raise ValueError("nonprinting character in token")
    return sentences


def sheet_rows(model, sentences):
    for sid, words in enumerate(sentences, 1):
        for i, (word, row) in enumerate(zip(words, predict(model, words, explain=True)), 1):
            effects = ", ".join(f"{f} {v:+.3f}" for f,v in row["effects"])
            margin = "" if row["margin"] is None else f"{row['margin']:.8f}"
            yield [str(sid), str(i), word, row["tag"], "", row["runner"] or "",
                   margin, "known" if row["seen"] else "OOV", effects]


def sheet_stamp(model, sentences):
    return f"# margin-tagger-1 model={digest(model)} source={digest(sentences)}"


def make_sheet(model, text):
    sentences = tokenize(text)
    stream = io.StringIO(newline="")
    stream.write(sheet_stamp(model, sentences) + "\n")
    writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
    writer.writerow(FIELDS)
    writer.writerows(sheet_rows(model, sentences))
    return stream.getvalue()


def apply_sheet(model, text, worksheet, accept_rest=False):
    sentences = tokenize(text)
    stream = io.StringIO(worksheet, newline="")
    if stream.readline().rstrip("\r\n") != sheet_stamp(model, sentences):
        raise ValueError("worksheet belongs to another model or input")
    reader = csv.reader(stream, delimiter="\t", strict=True)
    if tuple(next(reader, ())) != FIELDS:
        raise ValueError("worksheet column header mismatch")
    out = []
    for expected in sheet_rows(model, sentences):
        sid, index, form, suggested = expected[:4]
        given = next(reader, [])
        if given[:4] != expected[:4] or given[5:] != expected[5:] or len(given) != len(FIELDS):
            raise ValueError(f"row mismatch at {sid}/{index}: only edit reviewed")
        final = given[4].strip()
        if not final and not accept_rest:
            raise ValueError(f"unreviewed token {sid}/{index} ({form})")
        if final and final not in UPOS:
            raise ValueError(f"unknown UPOS {final!r} at {sid}/{index}")
        status = "BatchAccepted" if not final else "Accepted" if final == suggested else "Corrected"
        if index == "1":
            if out:
                out.append("")
            out.extend([f"# sent_id = sheet-{sid}", "# text = " + " ".join(sentences[int(sid)-1])])
            if sid == "1":
                out.insert(0, sheet_stamp(model, sentences))
        misc = f"SuggestedUPOS={suggested}|Review={status}"
        out.append("\t".join([index, form, "_", final or suggested, "_", "_", "_", "_", "_", misc]))
    if next(reader, None) is not None:
        raise ValueError("unexpected extra worksheet rows")
    return "\n".join(out) + "\n\n"
