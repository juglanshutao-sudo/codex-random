"""Order and count nonnegative gaps from a verified residue certificate."""


class GapIndex:
    def __init__(self, cert, domain):
        if domain not in {"ambient", "normalized"}:
            raise ValueError("domain must be ambient or normalized")
        self.domain = domain
        self.scale = cert["gcd"] if domain == "ambient" else 1
        self.m = cert["modulus"]
        self.labels = cert["minima"]
        self.genus = sum(v // self.m for v in self.labels)
        self.frobenius = max(self.labels) - self.m

    def within_lattice(self, end):
        """Count normalized gaps in [0, end]."""
        if end < 0:
            return 0
        if end >= self.frobenius:
            return self.genus
        return sum(min(v // self.m, (end-r) // self.m + 1)
                   for r, v in enumerate(self.labels) if r <= end)

    def parts(self, end):
        """Counts of off-lattice and on-lattice gaps through inclusive end."""
        if end < 0:
            return 0, 0
        quotient = end // self.scale
        return end - quotient, self.within_lattice(quotient)

    def interval(self, start, end):
        if start > end:
            raise ValueError("start must be less than or equal to end")
        old_off, old_on = self.parts(start-1)
        off, on = self.parts(end)
        return {"domain": self.domain, "start": start, "end": end, "count": off+on-old_off-old_on,
                "off_lattice": off-old_off, "on_lattice": on-old_on,
                "rank_before": old_off+old_on, "rank_through": off+on}

    def select(self, k):
        if k < 1:
            raise ValueError("gap index is one-based and must be positive")
        scale = self.scale
        if scale == 1 and k > self.genus:
            raise ValueError(f"index {k} exceeds this domain's {self.genus} gaps")
        # Every on-lattice gap has appeared by this boundary. Beyond it, only
        # off-lattice integers occur, which can be selected by direct division.
        high = max(0, scale * self.frobenius)
        if k > sum(self.parts(high)):
            block, offset = divmod(k-self.genus-1, scale-1)
            value = block * scale + offset + 1
        else:
            low = 1
            while low < high:
                mid = (low+high)//2
                if sum(self.parts(mid)) >= k:
                    high = mid
                else:
                    low = mid+1
            value = low
        receipt = self.interval(value, value)
        return {"domain": self.domain, "index": k, "value": value,
                "reason": "off-lattice" if receipt["off_lattice"] else "below-residue-minimum",
                "rank_before": receipt["rank_before"], "rank_through": receipt["rank_through"]}
