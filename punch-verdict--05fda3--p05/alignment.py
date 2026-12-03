"""Count distinct longest ordered index matchings and select one by rank."""


class Alignment:
    def __init__(self, accepts, punches):
        self.accepts = accepts
        self.punches = punches
        rows, cols = len(accepts), len(punches)
        self.length = [[0] * (cols + 1) for _ in range(rows + 1)]
        # An empty optimal matching is one explanation, even with no shared code.
        self.ways = [[1] * (cols + 1) for _ in range(rows + 1)]
        for i in range(rows - 1, -1, -1):
            for j in range(cols - 1, -1, -1):
                down = self.length[i + 1][j]
                right = self.length[i][j + 1]
                diagonal = self.length[i + 1][j + 1]
                match = punches[j] in accepts[i]
                best = max(down, right, diagonal + int(match))
                ways = 0
                if down == best:
                    ways += self.ways[i + 1][j]
                if right == best:
                    ways += self.ways[i][j + 1]
                if diagonal == best:
                    # Skipping both positions belongs to both skip families.
                    ways -= self.ways[i + 1][j + 1]
                if match and diagonal + 1 == best:
                    ways += self.ways[i + 1][j + 1]
                self.length[i][j], self.ways[i][j] = best, ways
        self.best = self.length[0][0]
        self.count = self.ways[0][0]

    def witness(self, rank):
        """One-based. Earlier positions match first, ties use earlier card rows."""
        if not 1 <= rank <= self.count:
            raise ValueError(f"解释序号 {rank} 超出 1..{self.count}")
        pairs = []
        start = 0
        for i, allowed in enumerate(self.accepts):
            target = self.length[i][start]
            if not target:
                break
            for j in range(start, len(self.punches)):
                if self.punches[j] not in allowed or self.length[i + 1][j + 1] + 1 != target:
                    continue
                family = self.ways[i + 1][j + 1]
                if rank <= family:
                    pairs.append((i, j))
                    start = j + 1
                    break
                rank -= family
            # The remaining family, if any, skips this route position.
        return pairs

    def participation(self):
        """Number of optimal explanations using each visit and each raw punch."""
        backwards = Alignment(list(reversed(self.accepts)), list(reversed(self.punches)))
        rows, cols = len(self.accepts), len(self.punches)
        visits, punches = [0]*rows, [0]*cols
        for i, allowed in enumerate(self.accepts):
            for j, code in enumerate(self.punches):
                if code not in allowed:
                    continue
                before = backwards.length[rows-i][cols-j]
                after = self.length[i+1][j+1]
                if before + 1 + after == self.best:
                    uses = backwards.ways[rows-i][cols-j] * self.ways[i+1][j+1]
                    visits[i] += uses
                    punches[j] += uses
        return visits, punches
