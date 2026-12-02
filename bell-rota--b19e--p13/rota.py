"""Exact assignment of timed bell attacks to named hands, in integer milliseconds."""
from collections import Counter
from dataclasses import dataclass
from itertools import groupby


@dataclass(frozen=True)
class Hand:
    name: str
    change: int
    bells: frozenset | None


@dataclass(frozen=True)
class Note:
    id: int
    at: int
    end: int
    bell: str
    pin: str | None
    previous: int


@dataclass(frozen=True)
class Score:
    title: str
    hands: tuple
    notes: tuple


def fields(obj, required, optional=()):
    if not isinstance(obj, dict):
        raise ValueError("expected a JSON object")
    missing = set(required) - obj.keys()
    extra = obj.keys() - set(required) - set(optional)
    if missing or extra:
        raise ValueError(f"missing fields {sorted(missing)}, unknown fields {sorted(extra)}")


def integer(value, low=0):
    if type(value) is not int or not low <= value <= 10**12:
        raise ValueError(f"expected an integer in [{low}, 1000000000000]")
    return value


def label(value):
    if not isinstance(value, str) or not value.isprintable() or not value.strip() or len(value)>100:
        raise ValueError("expected a printable, nonblank label of at most 100 characters")
    return value


def parse(data):
    fields(data, ("title","hands","notes"))
    title = label(data["title"])
    if not isinstance(data["hands"], list) or not 1 <= len(data["hands"]) <= 12:
        raise ValueError("provide 1–12 available hands")
    hands = []
    for h in data["hands"]:
        fields(h, ("ringer","side","change_ms"), ("bells",))
        ringer = label(h["ringer"])
        if "." in ringer or h["side"] not in ("L","R"):
            raise ValueError("use a ringer name without dots and side L or R")
        bells = None
        if "bells" in h:
            if not isinstance(h["bells"],list):
                raise ValueError("bells must be a list of bell IDs")
            bells = frozenset(label(b) for b in h["bells"])
        hands.append(Hand(ringer+"."+h["side"],integer(h["change_ms"]),bells))
    names = {h.name for h in hands}
    if len(names) != len(hands):
        raise ValueError("duplicate ringer/side")
    if not isinstance(data["notes"],list) or not 1 <= len(data["notes"]) <= 512:
        raise ValueError("provide 1–512 attacks")
    raw = []
    for n in data["notes"]:
        fields(n, ("at_ms","hold_ms","bell"), ("hand",))
        at = integer(n["at_ms"])
        if "hand" in n and label(n["hand"]) not in names:
            raise ValueError("unknown hand pin")
        raw.append((at,at+integer(n["hold_ms"],1),label(n["bell"]),n.get("hand")))
    last, notes = {}, []
    for i,(at,end,bell,pin) in enumerate(sorted(raw,key=lambda r:r[0])):
        notes.append(Note(i,at,end,bell,pin,last.get(bell,-1)))
        last[bell] = i
    return Score(title,tuple(hands),tuple(notes))


def availability(score, note, h, last):
    hand = score.hands[h]
    if (note.pin and note.pin != hand.name) or (hand.bells is not None and note.bell not in hand.bells):
        return None
    previous = note.previous
    if previous == last:
        return ("keep",score.notes[last].end) if last >= 0 else ("preload",0)
    end = max(score.notes[n].end for n in (last,previous) if n >= 0)
    return "pickup", end + hand.change


def hall_witness(choices):
    """Find a deficient subset by alternating paths from unmatched attacks."""
    matched = {}
    def augment(i,seen):
        for h in choices[i]:
            if h in seen:
                continue
            seen.add(h)
            if h not in matched or augment(matched[h],seen):
                matched[h] = i
                return True
        return False
    for i in range(len(choices)):
        augment(i,set())
    notes = set(range(len(choices))) - set(matched.values())
    pending = list(notes)
    hands = set()
    while pending:
        i = pending.pop()
        for h in choices[i]:
            if h not in hands:
                hands.add(h)
                j = matched.get(h)
                if j is not None and j not in notes:
                    notes.add(j)
                    pending.append(j)
    assert len(hands) < len(notes)
    return tuple(sorted(notes)),tuple(sorted(hands))


@dataclass(slots=True)
class Link:
    cost: int
    assignment: tuple
    parent: object


class BudgetReached(Exception):
    pass


def solve(score, budget=500000):
    integer(budget,1)
    hands = score.hands
    frontier = {(-1,) * len(hands): Link(0,(),None)}
    sizes = []
    work = 0
    for at, group in groupby(score.notes,key=lambda n:n.at):
        chord = tuple(group)
        common = {"at_ms":at,"frontier_states":len(frontier),"prefix_sizes":list(sizes)}
        for n in chord:
            if n.previous >= 0 and score.notes[n.previous].end > at:
                return {"status":"impossible","certificate":dict(common,reason="one_physical_bell",
                        bell=n.bell,previous_attack=n.previous,release_ms=score.notes[n.previous].end,
                        attack=n.id)}
        if len(chord)>len(hands):
            return {"status":"impossible","certificate":dict(common,reason="chord_capacity",
                    attacks=[n.id for n in chord],available_hands=[h.name for h in hands])}
        following = {}
        groups = Counter()
        examples = {}
        for state, parent in frontier.items():
            edges = []
            details = []
            for n in chord:
                choices = {}
                delays = {}
                for h,last in enumerate(state):
                    work += 1
                    if work>budget:
                        return {"status":"undetermined","at_ms":at,"budget":budget,"completed_chords":len(sizes)}
                    entry = availability(score,n,h,last)
                    if entry is None:
                        continue
                    action,ready = entry
                    if ready <= at:
                        choices[h] = int(action=="pickup")
                    else:
                        delays[hands[h].name] = ready
                edges.append(choices)
                details.append(delays)
            order = sorted(range(len(chord)),key=lambda i:len(edges[i]))
            assigned = [-1]*len(chord)
            complete = False
            def extend(depth,used,cost):
                nonlocal work, complete
                if depth==len(chord):
                    complete = True
                    next_state = list(state)
                    for n,h in zip(chord,assigned):
                        next_state[h] = n.id
                    key = tuple(next_state)
                    if key not in following or cost<following[key].cost:
                        following[key] = Link(cost,tuple(assigned),parent)
                    return
                i = order[depth]
                for h,change in edges[i].items():
                    work += 1
                    if work>budget:
                        raise BudgetReached()
                    if h in used:
                        continue
                    assigned[i] = h
                    extend(depth+1, used | {h}, cost+change)
            try:
                extend(0,set(),parent.cost)
            except BudgetReached:
                return {"status":"undetermined","at_ms":at,"budget":budget,"completed_chords":len(sizes)}
            if not complete and not following:
                witness = hall_witness(edges)
                groups[witness] += 1
                if witness not in examples:
                    examples[witness] = [{"attack":chord[i].id,"later_ready_ms":details[i]} for i in witness[0]]
        if not following:
            failures = [{"attacks":[chord[i].id for i in ns],"hands":[hands[h].name for h in hs],
                         "states":count,"example_delays":examples[(ns,hs)]} for (ns,hs),count in groups.items()]
            return {"status":"impossible","certificate":dict(common,reason="no_matching",hall_groups=failures)}
        sizes.append(len(following))
        frontier = following
    link = min(frontier.values(),key=lambda node:node.cost)
    cost = link.cost
    chunks = []
    while link.parent is not None:
        chunks.append(link.assignment)
        link = link.parent
    assignment = [h for chunk in reversed(chunks) for h in chunk]
    return {"status":"feasible","changes":cost,"rows":make_rows(score,assignment),"prefix_sizes":sizes}


def make_rows(score,assignment):
    last = [-1]*len(score.hands)
    rows = []
    for n,h in zip(score.notes,assignment):
        hand = score.hands[h]
        action,ready = availability(score,n,h,last[h])
        owner = score.hands[assignment[n.previous]].name if n.previous>=0 else None
        rows.append({"attack":n.id,"at_ms":n.at,"release_ms":n.end,"bell":n.bell,"hand":hand.name,
                     "action":action,"from_hand":owner,"earliest_ms":ready})
        last[h] = n.id
    return rows
