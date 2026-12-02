"""Crossword audit engine. Coordinates and character positions are one-based in reports."""
from collections import defaultdict, deque
import re
from matching import maximum_matching, supported_words

WORD = re.compile(r'[A-Za-z]+', re.ASCII)
ROW = re.compile(r'[.#A-Za-z]+', re.ASCII)
MAX_EDGES = 150_000


class PuzzleError(ValueError):
    pass


def prepare(raw, word_override=None):
    if not isinstance(raw, dict):
        raise PuzzleError('Puzzle must be a JSON object')
    unknown = set(raw) - {'grid', 'words', 'locks', 'title'}
    if unknown:
        raise PuzzleError('Unknown input field(s): ' + ', '.join(sorted(unknown)))
    title = raw.get('title', 'Untitled puzzle')
    if not isinstance(title, str) or len(title) > 200:
        raise PuzzleError('title must be a string, at most 200 characters')
    grid = raw.get('grid')
    if not isinstance(grid, list) or not 1 <= len(grid) <= 31:
        raise PuzzleError('grid must have 1–31 rows')
    if any(not isinstance(row, str) or not 1 <= len(row) <= 31 or not ROW.fullmatch(row)
           for row in grid):
        raise PuzzleError('Grid rows must contain 1–31 ASCII letters, dots or #')
    if any(len(row) != len(grid[0]) for row in grid):
        raise PuzzleError('All grid rows must have the same width')
    grid = [row.upper() for row in grid]
    raw_words = raw.get('words') if word_override is None else word_override
    if not isinstance(raw_words, list) or len(raw_words) > 30_000:
        raise PuzzleError('Supply words as a JSON array or --words FILE, up to 30000 entries')
    if any(not isinstance(w, str) or not 2 <= len(w) <= 31 or not WORD.fullmatch(w)
           for w in raw_words):
        raise PuzzleError('Each word must contain 2–31 ASCII letters')
    words = sorted({w.upper() for w in raw_words})
    slots, crossings, orphan = extract(grid)
    if not slots:
        raise PuzzleError('Grid has no across or down run of at least two cells')
    locks = raw.get('locks', {})
    if not isinstance(locks, dict):
        raise PuzzleError('locks must map slot IDs to words')
    snapshot = dict(title=title, grid=grid, words=words, locks={})
    for slot_id, value in locks.items():
        snapshot['locks'][slot_id] = validate_lock(snapshot, slots, slot_id, value)
    return snapshot, slots, crossings, orphan, len(raw_words) - len(words)


def extract(grid):
    height, width = len(grid), len(grid[0])
    slots, occupants, number = {}, defaultdict(list), 0
    for r, row in enumerate(grid):
        for c, ch in enumerate(row):
            if ch == '#':
                continue
            directions = []
            if (c == 0 or row[c-1] == '#') and c+1 < width and row[c+1] != '#':
                directions.append(('A', 0, 1))
            if (r == 0 or grid[r-1][c] == '#') and r+1 < height and grid[r+1][c] != '#':
                directions.append(('D', 1, 0))
            if directions:
                number += 1
            for direction, dr, dc in directions:
                cells = []
                rr, cc = r, c
                slot = f'{number}{direction}'
                while rr < height and cc < width and grid[rr][cc] != '#':
                    cell = (rr+1, cc+1)
                    occupants[cell].append((slot, len(cells)))
                    cells.append(cell)
                    rr += dr
                    cc += dc
                slots[slot] = dict(cells=cells, pattern=''.join(grid[y-1][x-1] for y,x in cells))
    crossings = []
    for cell, positions in sorted(occupants.items()):
        if len(positions) == 2:
            (a, i), (b, j) = positions
            crossings.append((a, i, b, j, cell))
    orphan = [(r+1, c+1) for r, row in enumerate(grid) for c, ch in enumerate(row)
              if ch != '#' and (r+1, c+1) not in occupants]
    return slots, crossings, orphan


def validate_lock(puzzle, slots, slot, word):
    if slot not in slots:
        raise PuzzleError(f'Unknown slot {slot}. Use a numbered ID such as 1A')
    if not isinstance(word, str) or not WORD.fullmatch(word):
        raise PuzzleError('Lock must be an ASCII word')
    word = word.upper()
    if word not in puzzle['words']:
        raise PuzzleError(f'{word} is absent from the active lexicon')
    if not fits(slots[slot]['pattern'], word):
        raise PuzzleError(f"{slot} has pattern {slots[slot]['pattern']}; {word} does not fit")
    return word


def fits(pattern, word):
    return len(pattern) == len(word) and all(p == '.' or p == w for p, w in zip(pattern, word))


def initial_domains(puzzle, slots):
    by_length = defaultdict(list)
    for word in puzzle['words']:
        by_length[len(word)].append(word)
    cached, domains, edge_count = {}, {}, 0
    for s, data in slots.items():
        pattern = data['pattern']
        if s in puzzle['locks']:
            choices = {puzzle['locks'][s]}
        else:
            if pattern not in cached:
                cached[pattern] = {word for word in by_length[len(pattern)] if fits(pattern, word)}
            choices = cached[pattern]
        edge_count += len(choices)
        if edge_count > MAX_EDGES:
            raise PuzzleError('More than 150000 candidate edges; narrow the lexicon or fix grid letters')
        domains[s] = choices.copy()
    return domains


def adjacency(slots, crossings):
    arcs = {s: [] for s in slots}
    for a, i, b, j, cell in crossings:
        arcs[a].append((a, i, b, j, cell))
        arcs[b].append((b, j, a, i, cell))
    return arcs


def propagate(domains, arcs, trace=None):
    queue = deque(arc for neighbors in arcs.values() for arc in neighbors)
    pending = set(queue)
    while queue:
        arc = queue.popleft()
        pending.remove(arc)
        s, pos, neighbor, other_pos, cell = arc
        supported = {w[other_pos] for w in domains[neighbor]}
        removed = {w for w in domains[s] if w[pos] not in supported}
        if not removed:
            continue
        domains[s] -= removed
        if trace is not None:
            trace.append(dict(step=len(trace)+1, slot=s, position=pos+1,
                              neighbor=neighbor, neighbor_position=other_pos+1, cell=cell,
                              supported_letters=sorted(supported), removed=sorted(removed)))
        for _, i, predecessor, j, coord in arcs[s]:
            arc_back = (predecessor, j, s, i, coord)
            if predecessor != neighbor and arc_back not in pending:
                pending.add(arc_back)
                queue.append(arc_back)


def exact_search(puzzle, slots, domains, arcs, budget):
    """DFS visits at most budget nodes, with AC and matching used as sound filters."""
    nodes = 0

    def visit(current):
        nonlocal nodes
        if nodes >= budget:
            return 'budget-exhausted', None
        nodes += 1
        propagate(current, arcs)
        if any(not choices for choices in current.values()):
            return 'inconsistent', None
        match = maximum_matching(current)
        if match['hall']:
            return 'inconsistent', None
        # A matching is a candidate complete fill. Check every shared cell.
        letters = {}
        for slot, word in match['assignment'].items():
            for coord, ch in zip(slots[slot]['cells'], word):
                if coord in letters and letters[coord] != ch:
                    break
                letters[coord] = ch
            else:
                continue
            break
        else:
            grid = [[letters.get((r+1,c+1), ch) for c,ch in enumerate(row)]
                    for r,row in enumerate(puzzle['grid'])]
            return 'completed', dict(grid=[''.join(row) for row in grid], words=match['assignment'])
        branch = min((s for s in current if len(current[s]) > 1), key=lambda s: len(current[s]))
        for word in sorted(current[branch]):
            if nodes >= budget:
                return 'budget-exhausted', None
            # propagate replaces sets below via difference; independent copies isolate siblings.
            child = {s: values.copy() for s, values in current.items()}
            child[branch] = {word}
            status, result = visit(child)
            if status != 'inconsistent':
                return status, result
        return 'inconsistent', None

    status, solution = visit({s: ws.copy() for s,ws in domains.items()})
    return dict(status=status, nodes=nodes, budget=budget, solution=solution)


def audit(prepared, style='open', budget=0):
    puzzle, slots, crossings, orphan, duplicates = prepared
    domains = initial_domains(puzzle, slots)
    initial = {s:sorted(ws) for s,ws in domains.items()}
    arcs = adjacency(slots, crossings)
    trace = []
    propagate(domains, arcs, trace)
    match = maximum_matching(domains)
    supported = None if match["hall"] else supported_words(domains, match["assignment"])
    emptied = {step["slot"]: step for step in trace}
    checked = {cell for a,i,b,j,cell in crossings}
    diagnostics = []
    slot_reports = {}
    for s, data in slots.items():
        unchecked = [coord for coord in data['cells'] if coord not in checked]
        slot_reports[s] = dict(**data, unchecked=unchecked, initial=initial[s], domain=sorted(domains[s]))
        slot_reports[s]["distinct_support"] = sorted(supported[s]) if supported is not None else None
        if not initial[s]:
            diagnostics.append(dict(code='no-initial-candidate', slot=s, cell=data['cells'][0]))
        elif not domains[s]:
            cause = emptied[s]
            diagnostics.append(dict(code='crossing-wipeout', slot=s, cell=cause['cell'],
                                    trace_step=cause['step'], neighbor=cause['neighbor']))
        if style == 'fully-checked' and unchecked:
            diagnostics.append(dict(code='unchecked-letters', slot=s, cells=unchecked))
    for cell in orphan:
        diagnostics.append(dict(code='orphan-cell', cell=cell))
    local = 'inconsistent' if match['hall'] else 'checks-pass'
    if orphan:
        exact = dict(status='incomplete-layout', nodes=0, budget=budget, solution=None)
    elif budget == 0 or local == 'inconsistent':
        exact = dict(status='inconsistent' if local == 'inconsistent' else 'not-requested',
                     nodes=0, budget=budget, solution=None)
    else:
        exact = exact_search(puzzle, slots, domains, arcs, budget)
    return dict(schema='cross-slot.audit/1', puzzle=puzzle, duplicate_words_removed=duplicates,
                slots=slot_reports, crossings=[dict(a=a, a_pos=i+1, b=b, b_pos=j+1, cell=cell)
                                                for a,i,b,j,cell in crossings],
                style=style, orphan_cells=orphan, diagnostics=diagnostics, propagation=trace,
                matching=match, local_status=local, exact=exact)
