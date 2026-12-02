"""Replay format: a named start and ordered pit choices. Boards are re-derived."""
import json
import os
from pathlib import Path
import tempfile

from kalah import DEPTHS, NAMES, STARTS, initial, sow

FORMAT = "cairn-pass/1"
SEATS = ("south", "north", "both")


class Journal:
    def __init__(self, start="classic", first="south", seat="south", level="guide"):
        if start not in STARTS or first not in ("south", "north") or seat not in SEATS or level not in DEPTHS:
            raise ValueError("Invalid game setup.")
        self.start, self.first, self.seat, self.level = start, first, seat, level
        self.positions = [initial(start, 0 if first == "south" else 1)]
        self.events = []
        self.cursor = 0

    @property
    def current(self):
        return self.positions[self.cursor]

    def human(self, position):
        return position.side >= 0 and (self.seat == "both" or self.seat == NAMES[position.side].lower())

    def play(self, pit):
        event = sow(self.current, pit)
        self.events[self.cursor:] = [event]
        self.positions[self.cursor + 1:] = [event.after]
        self.cursor += 1
        return event

    def undo(self):
        for i in range(self.cursor - 1, -1, -1):
            if self.human(self.positions[i]):
                self.cursor = i
                return
        raise ValueError("No previous human decision.")

    def redo(self):
        if self.cursor == len(self.events):
            raise ValueError("No future moves saved.")
        self.cursor += 1
        while self.cursor < len(self.events) and not self.human(self.current):
            self.cursor += 1

    def save(self, path, *, replace_game=False):
        path = Path(path)
        if replace_game:
            if path.is_symlink() or not path.is_file():
                raise ValueError("Resave requires an existing regular replay file.")
            try:
                self.load(path)
            except (ValueError, OSError) as exc:
                raise ValueError("Resave needs an existing, valid Cairn Pass replay. Choose a new name with save.") from exc
        data = {"format": FORMAT, "start": self.start, "first": self.first, "seat": self.seat,
                "level": self.level, "cursor": self.cursor, "moves": [e.pit for e in self.events]}
        temp = None
        try:
            with tempfile.NamedTemporaryFile("w", dir=path.parent, delete=False, encoding="utf8") as f:
                temp = f.name
                json.dump(data, f, indent=2)
                f.write("\n")
            if replace_game:
                os.replace(temp, path)
            else:
                try:
                    os.link(temp, path)
                except FileExistsError as exc:
                    raise ValueError("File already exists. Use another name or resave an existing game.") from exc
        finally:
            if temp and os.path.exists(temp):
                os.unlink(temp)

    @classmethod
    def load(cls, path):
        data = json.loads(Path(path).read_text(encoding="utf8"))
        keys = {"format", "start", "first", "seat", "level", "cursor", "moves"}
        if not isinstance(data, dict) or set(data) != keys or data["format"] != FORMAT:
            raise ValueError("Unrecognized replay format.")
        if any(type(data[k]) is not str for k in ("start", "first", "seat", "level")):
            raise ValueError("Setup fields must be text.")
        journal = cls(data["start"], data["first"], data["seat"], data["level"])
        moves, cursor = data["moves"], data["cursor"]
        if not isinstance(moves, list) or type(cursor) is not int or not 0 <= cursor <= len(moves):
            raise ValueError("Invalid move list or cursor.")
        for i, pit in enumerate(moves, 1):
            try:
                journal.play(pit)
            except ValueError as exc:
                raise ValueError(f"Invalid replay move {i}: {exc}") from exc
        journal.cursor = cursor
        return journal
