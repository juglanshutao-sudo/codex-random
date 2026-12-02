"""Filing keys, maximum retained subsequences, and barcode-addressed shelf moves."""
from bisect import bisect_right
from dataclasses import dataclass
import json
import re


SPACE = r"[ \t\r\n]*"
CLASS = re.compile(rf"([ABCDEFGHJKLMNPQRSTUVZ][A-Z]{{0,2}}){SPACE}([0-9]{{1,4}})(?:{SPACE}\.{SPACE}([0-9]+))?")
CUTTER = re.compile(rf"{SPACE}(?:\.{SPACE})?([A-Z]){SPACE}([0-9]+)")
YEAR = re.compile(r"[ \t\r\n]+([1-9][0-9]{3})$")
FORMAT = "shelf-return/lc-subset-v1"
BARCODE = re.compile(r"[!-~]+")


def filing_key(original):
    label = original.strip(" \t\r\n")
    base = CLASS.match(label)
    if not base:
        raise ValueError("expected an uppercase LC class and a whole class number")
    letters, whole, fraction = base.groups()
    pos = base.end()
    cutters = []
    while match := CUTTER.match(label, pos):
        letter, digits = match.groups()
        cutters.append((letter, digits.rstrip("0")))
        pos = match.end()
    if not cutters:
        raise ValueError("expected a Cutter letter and digits after the class")
    year = ""
    if pos != len(label):
        date = YEAR.fullmatch(label, pos)
        if date is None:
            raise ValueError("unsupported text after Cutter: " + repr(label[pos:]))
        year = date[1]
    return letters, int(whole), (fraction or "").rstrip("0"), tuple(cutters), year


@dataclass(frozen=True)
class Book:
    barcode: str
    call_number: str
    scan_line: int
    catalog_line: int | None
    key: tuple

    def source(self):
        record = dict(barcode=self.barcode, call_number=self.call_number, scan_line=self.scan_line)
        if self.catalog_line is not None:
            record["catalog_line"] = self.catalog_line
        return record


def anchors(books):
    """Index the least tail of each possible length; record its actual predecessor."""
    tails, indices, previous = [], [], []
    for i, book in enumerate(books):
        length = bisect_right(tails, book.key)
        previous.append(indices[length - 1] if length else None)
        if length == len(tails):
            tails.append(book.key)
            indices.append(i)
        else:
            tails[length] = book.key
            indices[length] = i
    index = indices[-1] if indices else None
    kept = []
    while index is not None:
        kept.append(books[index].barcode)
        index = previous[index]
    return kept[::-1]


def stable_target(books):
    return [book.barcode for book in sorted(books, key=lambda book: book.key)]


def move_witness(books):
    kept = anchors(books)
    fixed = set(kept)
    target = stable_target(books)
    moves = []
    successor = None
    for barcode in reversed(target):
        if barcode not in fixed:
            moves.append(dict(barcode=barcode, before=successor))
        successor = barcode
    # Replay the actual witness before showing a worker the first instruction.
    if apply_moves([book.barcode for book in books], moves) != target:
        raise RuntimeError("placement witness did not reach the target")
    return kept, moves, target


def make_plan(books):
    kept, moves, target = move_witness(books)
    return dict(format=FORMAT, scan=[book.source() for book in books], anchors=kept,
                minimum_moves=len(moves), moves=moves, target=target)


def apply_moves(order, moves):
    """Replay one removal/insertion in constant time using identity-linked neighbours."""
    if not order:
        return []
    left = dict(zip(order, [None] + order[:-1]))
    right = dict(zip(order, order[1:] + [None]))
    head, tail = order[0], order[-1]
    for move in moves:
        book, before = move["barcode"], move["before"]
        prev, after = left[book], right[book]
        if prev is None:
            head = after
        else:
            right[prev] = after
        if after is None:
            tail = prev
        else:
            left[after] = prev
        prev = tail if before is None else left[before]
        left[book], right[book] = prev, before
        if prev is None:
            head = book
        else:
            right[prev] = book
        if before is None:
            tail = book
        else:
            left[before] = book
    result = []
    while head is not None:
        result.append(head)
        head = right[head]
    return result


def check_plan(books, plan):
    fields = {"format", "scan", "anchors", "minimum_moves", "moves", "target"}
    if type(plan) is not dict or set(plan) != fields or plan["format"] != FORMAT:
        raise ValueError("invalid plan schema or filing policy")
    # Canonical JSON distinguishes booleans from integers in source coordinates.
    if json.dumps(plan["scan"], sort_keys=True) != json.dumps([b.source() for b in books], sort_keys=True):
        raise ValueError("original scan, labels, or source lines differ from this plan")
    order = [book.barcode for book in books]
    known = set(order)
    target = stable_target(books)
    if plan["target"] != target:
        raise ValueError("target differs from the stable filing order")
    moves = plan["moves"]
    minimum = len(books) - len(anchors(books))
    if type(plan["minimum_moves"]) is not int or plan["minimum_moves"] != minimum:
        raise ValueError("incorrect minimum move count")
    if type(moves) is not list or len(moves) != minimum:
        raise ValueError("instruction count differs from the minimum")
    moved = set()
    for i, move in enumerate(moves, 1):
        if type(move) is not dict or set(move) != {"barcode", "before"}:
            raise ValueError(f"move {i} needs barcode and before")
        book, before = move["barcode"], move["before"]
        if type(book) is not str or book not in known or book in moved:
            raise ValueError(f"move {i} names an unknown or repeated barcode")
        if before is not None and (type(before) is not str or before not in known or before == book):
            raise ValueError(f"move {i} has an invalid destination")
        moved.add(book)
    if plan["anchors"] != [b for b in order if b not in moved]:
        raise ValueError("anchor list differs from the untouched books")
    result = apply_moves(order, moves)
    if result != target:
        raise ValueError("replayed instructions did not reach the target order")
    return result


def manifest_books(plan):
    """Recover and validate the embedded inventory for a barcode-only field rescan."""
    if type(plan) is not dict or type(plan.get("scan")) is not list:
        raise ValueError("saved plan needs a scan inventory")
    books, seen, catalog_lines = [], set(), set()
    last_line = 1
    for i, record in enumerate(plan["scan"], 1):
        if type(record) is not dict:
            raise ValueError(f"invalid record {i} in saved plan")
        code, label = record.get("barcode"), record.get("call_number")
        line, catalog = record.get("scan_line"), record.get("catalog_line")
        if type(code) is not str or not BARCODE.fullmatch(code) or code in seen:
            raise ValueError(f"invalid or duplicate barcode in saved record {i}")
        if type(label) is not str or type(line) is not int or line <= last_line:
            raise ValueError(f"invalid label or scan line in saved record {i}")
        if "catalog_line" in record:
            if type(catalog) is not int or catalog < 2 or catalog in catalog_lines:
                raise ValueError(f"invalid catalog line in saved record {i}")
            catalog_lines.add(catalog)
        books.append(Book(code, label, line, catalog, filing_key(label)))
        seen.add(code)
        last_line = line
    if catalog_lines and len(catalog_lines) != len(books):
        raise ValueError("inconsistent catalog provenance in saved inventory")
    check_plan(books, plan)
    return books


def compare_rescan(plan, observed):
    """Compare identities against the original stable target, including equivalent copies."""
    inventory = {book.barcode: book for book in manifest_books(plan)}
    rank = {barcode: i for i, barcode in enumerate(plan["target"], 1)}
    missing = [dict(barcode=b, call_number=inventory[b].call_number, target_position=pos)
               for b, pos in rank.items() if b not in observed]
    unexpected = []
    matched = []
    for position, (code, (line, _)) in enumerate(observed.items(), 1):
        if code not in inventory:
            unexpected.append(dict(barcode=code, rescan_position=position, rescan_line=line))
        else:
            matched.append(Book(code, inventory[code].call_number, line, None, (rank[code],)))
    _, moves, _ = move_witness(matched)
    if missing or unexpected:
        status = "inventory_mismatch"
    elif moves:
        status = "order_mismatch"
    else:
        status = "verified"
    return dict(format="shelf-return/rescan-v1", status=status, expected_count=len(rank),
                observed_count=len(observed), matched_count=len(matched), missing=missing,
                unexpected=unexpected, minimum_common_relocations=len(moves),
                moves=None if missing or unexpected else moves)
