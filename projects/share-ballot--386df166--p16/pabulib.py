"""Import the approval, single-budget slice of Pabulib. Ignore descriptive columns."""
import csv

from election import read_election


def read_pb(stream):
    rows = csv.reader(stream, delimiter=";", skipinitialspace=True, strict=True)
    sections = ("META", "PROJECTS", "VOTES")
    required = (("key", "value"), ("project_id", "cost"), ("voter_id", "vote"))
    tables = [{}, {}, {}]
    pos = -1
    header = None
    try:
        for raw in rows:
            cells = [v.strip() for v in raw]
            if not cells or cells == [""]:
                continue
            if len(cells) == 1 and cells[0] in sections:
                if pos + 1 >= len(sections) or cells[0] != sections[pos+1] or (pos >= 0 and header is None):
                    raise ValueError(f"unexpected section {cells[0]}")
                pos += 1
                header = None
                continue
            if pos < 0:
                raise ValueError("expected META at beginning")
            if header is None:
                if (not set(required[pos]).issubset(cells) or "" in cells or
                        len(cells) != len(set(cells))):
                    raise ValueError(f"invalid {sections[pos]} header")
                header = cells
                continue
            if len(cells) != len(header):
                raise ValueError(f"wrong field count in {sections[pos]}")
            record = dict(zip(header, cells))
            key_col, value_col = required[pos]
            key, value = record[key_col], record[value_col]
            if key in tables[pos]:
                raise ValueError(f"duplicate {sections[pos]} id {key!r}")
            if pos == 2:
                tables[pos][key] = [p.strip() for p in value.split(",")] if value else []
            else:
                tables[pos][key] = value
    except (csv.Error, ValueError) as exc:
        raise ValueError(f".pb line {rows.line_num}: {exc}") from exc
    if pos != 2 or header is None:
        raise ValueError("expected META, PROJECTS and VOTES sections with headers")
    metadata, costs, ballots = tables
    if metadata.get("vote_type") != "approval" or "budget" not in metadata:
        raise ValueError("single-budget approval instances with a budget are required")
    for field, expected in [("num_projects", len(costs)), ("num_votes", len(ballots))]:
        if field in metadata and int(metadata[field]) != expected:
            raise ValueError(f".pb {field} differs from actual rows")
    return read_election({"budget": metadata["budget"], "projects": costs, "ballots": ballots})
