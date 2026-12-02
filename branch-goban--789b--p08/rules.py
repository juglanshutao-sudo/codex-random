"""Immutable Go positions for locally legal review (simple ko, no suicide)."""

from dataclasses import dataclass, replace


LETTERS = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"


class Fault(ValueError):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


@dataclass(frozen=True)
class Position:
    width: int
    height: int
    board: bytes
    previous: bytes | None = None
    moves: int = 0
    taken_black: int = 0  # prisoners captured BY Black
    taken_white: int = 0
    next_player: str = "B"

    @classmethod
    def empty(cls, width, height):
        return cls(width, height, bytes(width * height))

    def point(self, token):
        if len(token) == 2 and all(c in LETTERS for c in token):
            x, y = (LETTERS.index(c) for c in token)
            if x < self.width and y < self.height:
                return y * self.width + x
        raise Fault("coordinate", f"{token!r} outside {self.width}×{self.height}")

    def label(self, point):
        return LETTERS[point % self.width] + LETTERS[point // self.width]

    def adjacent(self, point):
        x, y = point % self.width, point // self.width
        if x:
            yield point - 1
        if x + 1 < self.width:
            yield point + 1
        if y:
            yield point - self.width
        if y + 1 < self.height:
            yield point + self.width

    def group(self, board, point):
        stones, stack, has_liberty = {point}, [point], False
        color = board[point]
        while stack:
            for near in self.adjacent(stack.pop()):
                if board[near] == 0:
                    has_liberty = True
                elif board[near] == color and near not in stones:
                    stones.add(near)
                    stack.append(near)
        return stones, has_liberty

    def rectangle(self, token):
        if ":" not in token:
            yield self.point(token)
            return
        start, end = token.split(":", 1)
        a, b = self.point(start), self.point(end)
        left, right = a % self.width, b % self.width
        if left > right or a // self.width > b // self.width or a == b:
            raise Fault("rectangle", f"invalid point rectangle {token!r}")
        for y in range(a // self.width, b // self.width + 1):
            yield from range(y * self.width + left, y * self.width + right + 1)

    def setup(self, properties):
        board, seen = bytearray(self.board), set()
        for prop, stone in (("AB", 1), ("AW", 2), ("AE", 0)):
            for value in properties.get(prop, []):
                for p in self.rectangle(value):
                    if p in seen:
                        raise Fault("setup_overlap", f"setup point {self.label(p)} listed twice")
                    board[p] = stone
                    seen.add(p)
        player = properties.get("PL", [self.next_player])
        if player not in (["B"], ["W"]):
            raise Fault("player", "PL must have exactly one B or W")
        return replace(self, board=bytes(board), previous=None if seen else self.previous,
                       next_player=player[0])

    def play(self, color, token):
        next_player = "W" if color == "B" else "B"
        update = dict(moves=self.moves + 1, previous=self.board, next_player=next_player)
        if token == "" or (token == "tt" and max(self.width, self.height) <= 19):
            return replace(self, **update), []
        point = self.point(token)
        if self.board[point]:
            raise Fault("occupied", f"{token} already occupied")
        board = bytearray(self.board)
        stone = 1 if color == "B" else 2
        board[point] = stone
        removed, checked = set(), set()
        for near in self.adjacent(point):
            if board[near] != 3 - stone or near in checked:
                continue
            group, alive = self.group(board, near)
            checked.update(group)
            if not alive:
                removed.update(group)
        for p in removed:
            board[p] = 0
        if not self.group(board, point)[1]:
            raise Fault("suicide", f"{color}[{token}] leaves its group without a liberty")
        if board == self.previous:
            raise Fault("simple_ko", f"{color}[{token}] repeats the position before the preceding move")
        return replace(self, board=bytes(board),
                       taken_black=self.taken_black + (len(removed) if stone == 1 else 0),
                       taken_white=self.taken_white + (len(removed) if stone == 2 else 0),
                       **update), [self.label(p) for p in sorted(removed)]

    def simple_ko_forbidden(self):
        """Return the one point barred by simple ko for next_player, if any."""
        if self.previous is None or self.previous == self.board:
            return None
        # A single move can restore exactly one missing stone of its own color.
        stone = 1 if self.next_player == "B" else 2
        candidate = None
        for p, (before, now) in enumerate(zip(self.previous, self.board)):
            if before == stone and now == 0:
                if candidate is not None:
                    return None
                candidate = self.label(p)
        if candidate is not None:
            try:
                self.play(self.next_player, candidate)
            except Fault as err:
                if err.code == "simple_ko":
                    return candidate
        return None

    def rows(self):
        return ["".join(".XO"[v] for v in self.board[i:i + self.width])
                for i in range(0, len(self.board), self.width)]
