"""Compare shaping runs at matching glyph/cluster positions in font design units."""
import csv


def difference(before, after):
    return [b - a for a, b in zip(before, after)]


def compare(text, off, on):
    identity = lambda run: [(g["gid"], g["cluster"]) for g in run["glyphs"]]
    if identity(off) != identity(on):
        return None
    raw = text.encode("utf-8")
    starts = sorted(set(g["cluster"] for g in on["glyphs"]))
    ends = dict(zip(starts, starts[1:] + [len(raw)]))
    result = []
    for index, (a, b) in enumerate(zip(off["glyphs"], on["glyphs"])):
        start = a["cluster"]
        result.append(dict(index=index, gid=a["gid"], name=a["name"],
                           byte_start=start, byte_end=ends[start],
                           source=raw[start:ends[start]].decode("utf-8"),
                           advance=difference(a["advance"], b["advance"]),
                           offset=difference(a["offset"], b["offset"]),
                           origin=difference(a["origin"], b["origin"])))
    return result


def write_table(path, samples):
    axes = [f"{field}_{axis}" for field in ("advance", "offset", "origin") for axis in "xy"]
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file, delimiter="\t", lineterminator="\n")
        writer.writerow(["specimen", "text", "comparison", "index", "gid", "name",
                         "byte_start", "byte_end", "source", *axes])
        for serial, item in enumerate(samples, 1):
            rows = item["local_changes"]
            if rows is None:
                writer.writerow([serial, item["text"], "different glyph sequence", *([""] * 12)])
                continue
            for row in rows:
                writer.writerow([serial, item["text"], "matched", row["index"], row["gid"], row["name"],
                                 row["byte_start"], row["byte_end"], row["source"],
                                 *row["advance"], *row["offset"], *row["origin"]])
