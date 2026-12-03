"""Certify a supplied family against every support of minimum shadow size."""
from collections import Counter
from itertools import combinations
from math import comb


def validate_dimensions(n, k):
    if type(n) is not int or type(k) is not int or not 1 <= k <= n <= 64:
        raise ValueError("use integer dimensions 1 ≤ k ≤ n ≤ 64")
    if max(comb(n, k), comb(n, k - 1)) > 1000:
        raise ValueError("support search permits at most 1,000 members and 1,000 faces")


class SupportSearch:
    def __init__(self, n, k, m):
        validate_dimensions(n, k)
        self.n, self.k, self.m = n, k, m
        vertices = range(1, n + 1)
        self.members = list(combinations(vertices, k))
        if not 0 <= m <= len(self.members):
            raise ValueError("family size outside this layer")
        self.member_index = {member: i for i, member in enumerate(self.members)}
        self.faces = list(combinations(vertices, k - 1))
        face_bits = {face: 1 << i for i, face in enumerate(self.faces)}
        self.footprints = [sum(face_bits[f] for f in combinations(member, k - 1))
                           for member in self.members]
        # Every colex initial segment minimizes the shadow by Kruskal–Katona.
        # Construct that segment here independently of the integer cascade.
        colex = sorted(self.members, key=lambda member: tuple(reversed(member)))
        self.minimum = self.shadow(self.mask(colex[:m])).bit_count()
        self.candidates = comb(len(self.faces), self.minimum)
        if self.candidates * len(self.members) > 4_000_000:
            raise ValueError("this query exceeds 4,000,000 candidate-support/member checks")
        self.feasible = []
        for face_indices in combinations(range(len(self.faces)), self.minimum):
            support = sum(1 << index for index in face_indices)
            contained = sum(1 << i for i, need in enumerate(self.footprints)
                            if need & support == need)
            if contained.bit_count() >= m:
                self.feasible.append((support, contained))

    def mask(self, members):
        return sum(1 << self.member_index[s] for s in members)

    def shadow(self, mask):
        result = 0
        while mask:
            bit = mask & -mask
            result |= self.footprints[bit.bit_length() - 1]
            mask ^= bit
        return result

    def distance(self, mask):
        return min((mask & ~allowed).bit_count() for _, allowed in self.feasible)

    @staticmethod
    def unpack(mask, pool):
        return [value for i, value in enumerate(pool) if mask & (1 << i)]

    def explain(self, family):
        mask = self.mask(family)
        per_distance = Counter()
        best = self.m + 1
        for support, allowed in self.feasible:
            lost = (mask & ~allowed).bit_count()
            per_distance[lost] += 1
            if lost < best:
                best = lost
                chosen, available = support, allowed
        kept = available & mask
        removed = self.unpack(mask & ~available, self.members)
        added = self.unpack(available & ~mask, self.members)[:best]
        target = kept | self.mask(added)
        if self.shadow(target) != chosen or len(removed) != len(added):
            raise ArithmeticError("constructed endpoint does not attain its claimed shadow")
        initial_shadow = self.shadow(mask)
        return {
            "n": self.n, "k": self.k, "m": self.m, "family": sorted(family),
            "shadow": self.unpack(initial_shadow, self.faces), "shadow_size": initial_shadow.bit_count(),
            "minimum_shadow": self.minimum, "excess": initial_shadow.bit_count() - self.minimum,
            "candidate_supports": self.candidates, "feasible_supports": len(self.feasible),
            "support_distance_counts": dict(sorted(per_distance.items())),
            "maximum_retained": kept.bit_count(), "nearest_distance": best,
            "chosen_shadow": self.unpack(chosen, self.faces),
            "retained_members": self.unpack(kept, self.members),
            "replacements": [{"remove": gone, "add": new} for gone, new in zip(removed, added)],
            "nearest_family": self.unpack(target, self.members),
        }


def from_document(doc):
    if not isinstance(doc, dict) or not {"n", "k", "family"} <= doc.keys():
        raise ValueError("provide a JSON object with n, k, and family fields")
    n, k, raw = doc["n"], doc["k"], doc["family"]
    validate_dimensions(n, k)
    if not isinstance(raw, list):
        raise ValueError("family must be an array of members")
    family = set()
    for member in raw:
        if not isinstance(member, list) or len(member) != k:
            raise ValueError("each member must be a list of k vertex labels")
        if any(type(v) is not int or not 1 <= v <= n for v in member) or len(set(member)) != k:
            raise ValueError("use k distinct integer labels in [1,n] in each member")
        key = tuple(sorted(member))
        if key in family:
            raise ValueError("duplicate member in input family")
        family.add(key)
    return SupportSearch(n, k, len(family)).explain(family)
