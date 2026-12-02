"""Editable, source-bound TSV worksheet and POS-annotated CoNLL-U export."""
import csv
import io
import heapq
import re

from engine import UPOS, digest, margin_rank, predict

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


def priority_rows(model, sentences, limit):
    if limit < 1:
        raise ValueError("limit must be positive")
    rows = heapq.nsmallest(limit, sheet_rows(model, sentences), key=lambda row: margin_rank(row[6]))
    for row in rows:
        sid, index = map(int, row[:2])
        context = sentences[sid-1].copy()
        context[index-1] = "[" + row[2] + "]"
        yield row + [" ".join(context)]


def make_priority_sheet(model, text, limit):
    sentences = tokenize(text)
    stream = io.StringIO(newline="")
    stream.write(f"{sheet_stamp(model, sentences)} priority={limit}\n")
    writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
    writer.writerow((*FIELDS, "context"))
    writer.writerows(priority_rows(model, sentences, limit))
    return stream.getvalue()


def decisions_from_sheet(reader, expected_rows, allow_blank):
    decisions = {}
    for expected in expected_rows:
        sid, index, form = expected[:3]
        given = next(reader, [])
        if len(given) != len(expected) or given[:4] != expected[:4] or given[5:] != expected[5:]:
            raise ValueError(f"row mismatch at {sid}/{index}: only edit reviewed")
        final = given[4].strip()
        if not final and not allow_blank:
            raise ValueError(f"unreviewed token {sid}/{index} ({form})")
        if final and final not in UPOS:
            raise ValueError(f"unknown UPOS {final!r} at {sid}/{index}")
        decisions[(sid, index)] = final
    if next(reader, None) is not None:
        raise ValueError("unexpected extra worksheet rows")
    return decisions


def apply_sheet(model, text, worksheet, accept_rest=False):
    sentences = tokenize(text)
    stream = io.StringIO(worksheet, newline="")
    stamp = stream.readline().rstrip("\r\n")
    expected_stamp = sheet_stamp(model, sentences)
    priority = re.fullmatch(re.escape(expected_stamp) + r" priority=([1-9][0-9]*)", stamp)
    if stamp != expected_stamp and not priority:
        raise ValueError("worksheet belongs to another model or input")
    reader = csv.reader(stream, delimiter="\t", strict=True)
    columns = (*FIELDS, "context") if priority else FIELDS
    if tuple(next(reader, ())) != columns:
        raise ValueError("worksheet column header mismatch")
    rows = priority_rows(model, sentences, int(priority[1])) if priority else sheet_rows(model, sentences)
    decisions = decisions_from_sheet(reader, rows, allow_blank=accept_rest and not priority)
    out = [stamp]
    for sid, words in enumerate(sentences, 1):
        if sid > 1:
            out.append("")
        out.extend([f"# sent_id = sheet-{sid}", "# text = " + " ".join(words)])
        for index, (form, guess) in enumerate(zip(words, predict(model, words)), 1):
            suggested = guess["tag"]
            final = decisions.get((str(sid), str(index)))
            if final:
                status = "Accepted" if final == suggested else "Corrected"
            elif accept_rest:
                final, status = suggested, "BatchAccepted"
            else:
                final, status = "_", "Pending"
            misc = f"SuggestedUPOS={suggested}|Review={status}"
            out.append("\t".join([str(index), form, "_", final, "_", "_", "_", "_", "_", misc]))
    return "\n".join(out) + "\n\n"
