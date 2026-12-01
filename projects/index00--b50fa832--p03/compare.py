"""Align different CUE layouts on the disc timeline and compare bounded PCM blocks."""
from delivery import first_difference, from_source


def location(row, offset):
    local = row["source_start"]
    return dict(track=row["track"], role=row["role"], source=row["source"],
                source_frame=None if local is None else local+offset)


def compare(left, right):
    ledgers = [left.ledger, right.ledger]
    markers = [{(m["track"], m["index"]): m["disc_frame"] for m in ledger["indices"]}
               for ledger in ledgers]
    mark_diffs = [dict(track=k[0], index=k[1], left=markers[0].get(k), right=markers[1].get(k))
                  for k in sorted(markers[0].keys() | markers[1].keys())
                  if markers[0].get(k) != markers[1].get(k)]
    i = j = pos = 0
    rows, first = [], None
    ends = [d["frames"] for d in ledgers]
    audio_equal, roles_equal = ends[0] == ends[1], ends[0] == ends[1]
    while pos < max(ends):
        a = left.ledger["spans"][i] if pos < ends[0] else None
        b = right.ledger["spans"][j] if pos < ends[1] else None
        end = min(x["disc_start"]+x["frames"] for x in (a,b) if x)
        count = end-pos
        la = location(a, pos-a["disc_start"]) if a else None
        lb = location(b, pos-b["disc_start"]) if b else None
        row = dict(disc_start=pos, frames=count, left=la, right=lb)
        if a and b:
            offset = 0
            row["audio"] = "equal"
            row["attribution_equal"] = (la["role"], la["track"]) == (lb["role"], lb["track"])
            for l, r in zip(from_source(left, a, pos-a["disc_start"], count),
                            from_source(right, b, pos-b["disc_start"], count)):
                if l != r:
                    frame, channel, lv, rv = first_difference(l, r)
                    frame += offset
                    row["first_difference"] = dict(disc_frame=pos+frame, channel=channel,
                                                   left_value=lv, right_value=rv,
                                                   left=location(a, pos+frame-a["disc_start"]),
                                                   right=location(b, pos+frame-b["disc_start"]))
                    row["audio"] = "different"
                    if first is None:
                        first = row["first_difference"]
                    break
                offset += len(l)//4
        else:
            row["audio"] = "left-only" if a else "right-only"
            row["attribution_equal"] = False
        rows.append(row)
        audio_equal &= row["audio"] == "equal"
        roles_equal &= row["attribution_equal"]
        pos = end
        if a and pos == a["disc_start"] + a["frames"]:
            i += 1
        if b and pos == b["disc_start"] + b["frames"]:
            j += 1
    return dict(equivalent=audio_equal and roles_equal and not mark_diffs,
                audio_equal=audio_equal, attribution_equal=roles_equal, index_differences=mark_diffs,
                left_frames=ends[0], right_frames=ends[1], first_pcm_difference=first,
                intervals=rows)
