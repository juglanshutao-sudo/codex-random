"""A screen-reader-friendly expedition through the saltworks. Python 3.10+."""
from marsh import (BRASSES, BRIDGES, CLUES, COMPASS, FIXTURES, LAYERS, NAMES,
                   POCKETS, RAW_TURNS, REVERSE_CUTS, SIZE, START, WAYBILLS, composite, neighbor,
                   rotate, rotate_cell, route_rows)

HELP = """look       Read the fixture here, exits and the engraving facing you.
clue       Read the current waybill.
go C2      Walk one edge to an adjacent post. Directions like 'go east' work too.
back       Undo one move on this leg.  return   Retrace to the last find.
stamp      Inspect this fixture after following both instructions.
album      Read the paper stamps collected, including their printed corners.
press 0 1 2 3   Turn each collected stamp clockwise by the specified quarter turns.
brasses    Read the five candidate brass rubbings, their approaches and cells.
pockets    Read which crew used each far-foot mark.
search CUT CREW   Lift the named crew pocket under the matching bridge foot.
log        Read earned finds and current walk.  quit   End the session."""
INTRO = """THE FIFTH IMPRESSION / Keeper's field book
Start at B2. Recover four stamps, then carry their combined picture back to
one bridge foot. The entire survey is fictional. You need no printer or mouse.
A through E run west to east. Rows 1 through 6 run north to south. Adjacent
letters or rows share a path. Left and right follow your heading over the
bridge. 'look' describes what you can see from this end. Type 'help' for the
commands. On a wrong trail use 'back' or 'return'. No move costs a stamp."""


def cell_names(cells):
    return " / ".join(f"row {y+1}: " + (", ".join(chr(65+x) for x in range(SIZE)
                      if (x, y) in cells) or "empty") for y in range(SIZE))


def corner_name(cell):
    return ("north" if cell[1] == 0 else "south") + ("west" if cell[0] == 0 else "east")


def stamp_text(i):
    turns = RAW_TURNS[i]
    triangle = corner_name(rotate_cell((0, 0), turns))
    ring = corner_name(rotate_cell((8, 0), turns))
    return (f"Stamp {i+1}, {NAMES[i]}. Triangle at {triangle}; ring at {ring}. "
            + cell_names(rotate(LAYERS[i], turns)))


class Expedition:
    def __init__(self):
        self.walk = [START]
        self.finds = []
        self.rubbing = None
        self.done = False

    def clue(self):
        i = len(self.finds)
        if i < 4:
            return f"Waybill {i+1}. {WAYBILLS[i]}"
        return ("Register all stamps triangle northwest and ring northeast. Combine filled cells. "
                "Compare the entire rubbing with 'brasses'. Walk from your fourth find to the "
                "matching face. Read its cut with 'look', identify its crew with 'pockets', then 'search CUT CREW'.")

    def look(self):
        here = self.walk[-1]
        lines = [f"{here}. Fixture: {FIXTURES.get(here, 'bare post')}."]
        for i, bearing in enumerate(COMPASS):
            dest = neighbor(here, i)
            if not dest:
                continue
            path = ("brass footbridge" if any({here, dest} == {a, b}
                    for a, b, _, _ in BRASSES) else "plain causeway")
            for a, b, label, ab, ba in BRIDGES:
                if (here, dest) == (a, b):
                    path = f"{label} bridge, your entry stone: {ab}"
                elif (here, dest) == (b, a):
                    path = f"{label} bridge, your entry stone: {ba}"
            lines.append(f"{bearing} to {dest}: {path}.")
        if len(self.walk) > 1:
            approach = tuple(self.walk[-2:])
            for i, (a, b, cut, _) in enumerate(BRASSES):
                if approach == (a, b):
                    lines.append(f"Far-foot cut on this approach: {cut}.")
                elif approach == (b, a):
                    lines.append(f"Far-foot cut on this approach: {REVERSE_CUTS[i]}.")
        return "\n".join(lines)

    def act(self, line):
        words = line.casefold().split()
        if not words:
            return "Type 'look' to survey this post, or 'help'."
        cmd, *args = words
        if cmd in ("help", "look", "clue", "album", "brasses", "pockets", "log", "return", "back", "stamp") and args:
            return f"Use '{cmd}' by itself."
        if cmd == "help":
            return HELP
        if cmd == "look":
            return self.look()
        if cmd == "clue":
            return self.clue()
        if cmd == "album":
            return "\n".join(stamp_text(i) for i in range(len(self.finds))) or "The album is empty."
        if cmd == "pockets":
            return "\n".join(f"{crew} pocket: " + ", ".join(marks) for crew,marks in POCKETS.items())
        if cmd == "brasses":
            return "\n".join(f"Approach {a} to {b}. {cell_names(plate)}"
                             for a, b, _, plate in BRASSES)
        if cmd == "log":
            logs = [f"{i+1}. {' - '.join(path)}: {NAMES[i]}" for i, path in enumerate(self.finds)]
            return "\n".join(logs + ["Current walk: " + " - ".join(self.walk)])
        if cmd == "return":
            self.walk = self.walk[:1]
            return self.look()
        if cmd == "back":
            if len(self.walk) > 1:
                self.walk.pop()
            return self.look()
        if cmd == "go":
            if len(args) != 1:
                return "Use 'go B2' or 'go west'."
            here = self.walk[-1]
            dest = (neighbor(here, COMPASS.index(args[0])) if args[0] in COMPASS
                    else args[0].upper())
            if not dest or dest not in [neighbor(here, i) for i in range(4)]:
                return f"No single path there from {here}. Type 'look' for exits."
            self.walk.append(dest)
            return self.look()
        if cmd == "stamp":
            i = len(self.finds)
            if i == 4:
                return "The four stamps are in your album. Type 'clue' for the last walk."
            # Remove physically retraced edges on this leg while keeping the entire log.
            leg = [self.walk[0]]
            for site in self.walk[1:]:
                if site == self.walk[0]:
                    leg = [site]
                elif len(leg) > 1 and site == leg[-2]:
                    leg.pop()
                else:
                    leg.append(site)
            routes = route_rows(self.walk[0], CLUES[i])
            if not any(leg == [r['start'], r['via'], r['end']] and r['face_ok']
                       and r['goal_ok'] for r in routes):
                return ("No impression. Check the bridge, its near face, the turn and the fixture. "
                        "Use 'back' to retrace one edge or 'return' to start this leg again.")
            self.finds.append(self.walk.copy())
            self.walk = self.walk[-1:]
            return f"{NAMES[i]} stamped at {self.walk[0]}.\n" + self.clue()
        if cmd == "press":
            if len(self.finds) < 4:
                return "Four impressions are needed to use the press."
            if len(args) != 4 or any(a not in ("0", "1", "2", "3") for a in args):
                return "Enter four quarter-turns, each 0, 1, 2 or 3, in stamp order."
            self.rubbing = composite([r + int(a) for r, a in zip(RAW_TURNS, args)])
            return "Pressed cells, upright. " + cell_names(self.rubbing)
        if cmd == "search":
            if len(args) not in (1, 2):
                return "Read the far-foot cut, consult 'pockets', and use 'search CUT CREW'."
            if self.rubbing is None:
                return "Register the four stamps in the press first."
            if len(self.walk) < 2 or not any(
                (a, b) == tuple(self.walk[-2:]) and cut == args[0] and plate == self.rubbing
                for a, b, cut, plate in BRASSES):
                return "The rubbing, approach or cut disagrees. Recheck the album and this bridge face."
            if len(args) == 1:
                return "Cut confirmed. Read 'pockets' and enter 'search CUT CREW' to choose a pocket."
            if args[0] not in POCKETS.get(args[1], ()):
                return "That crew uses other marks. Check 'pockets' and try the far-foot cut again."
            self.done = True
            return ("Under the bridge foot: the fifth box. Its stamp shows the keeper's sun above a salt pan. "
                    "The lid reads 'For the hands that lifted the last pan.' Your walk is entered.\n" +
                    self.act("log"))
        return "Unknown command. Type 'help'."


def main():
    game = Expedition()
    print(INTRO, game.clue(), sep="\n\n")
    while not game.done:
        try:
            line = input("field book> ")
        except (EOFError, KeyboardInterrupt):
            print("\nField book closed.")
            return
        if line.strip().lower() == "quit":
            return
        print(game.act(line))


if __name__ == "__main__":
    main()
