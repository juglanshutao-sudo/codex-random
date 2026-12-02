"""Across Lite cell numbering, coordinates and complete crossing relationships."""


def map_slots(solution, width, height, clues):
    """Return a grid of numbers (# = block), slots, and whether clues can be assigned."""
    numbers = [["#" if value == 46 else "" for value in solution[i:i+width]]
               for i in range(0, len(solution), width)]
    entries = []
    members = {}
    number = 0
    for i, cell in enumerate(solution):
        if cell == 46:
            continue
        row, col = divmod(i, width)
        starts = []
        if col == 0 or solution[i-1] == 46:
            end = i
            while end < (row+1)*width and solution[end] != 46:
                end += 1
            if end-i >= 2:
                starts.append(("A", range(i, end)))
        if row == 0 or solution[i-width] == 46:
            end = i
            while end < width*height and solution[end] != 46:
                end += width
            if (end-i)//width >= 2:
                starts.append(("D", range(i, end, width)))
        if starts:
            number += 1
            numbers[row][col] = str(number)
        for direction, indices in starts:
            key = f"{number}{direction}"
            slots = list(indices)
            for offset, index in enumerate(slots, 1):
                members.setdefault(index, []).append((key, offset))
            entries.append({"id": key, "row": row+1, "col": col+1, "length": len(slots),
                            "indices": slots})
    matches = len(entries) == len(clues)
    for pos, entry in enumerate(entries):
        entry["clue"] = clues[pos]["text"] if matches else None
        entry["clue_offset"] = clues[pos]["offset"] if matches else None
        entry["crossings"] = []
        for here, index in enumerate(entry.pop("indices"), 1):
            for other, there in members[index]:
                if other != entry["id"]:
                    entry["crossings"].append({"position": here, "slot": other, "other_position": there})
    return numbers, entries, matches
