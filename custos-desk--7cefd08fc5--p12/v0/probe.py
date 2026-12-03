"""A two-system engraving proof. All coordinates are diatonic staff steps."""
import json
from pathlib import Path

def place(note, clef):
    letters = "CDEFGAB"
    absolute = lambda n: int(n[1]) * 7 + letters.index(n[0])
    return absolute(note) - absolute(clef[0] + "4") + 2 * (int(clef[1]) - 1)

def score(lines):
    answer = []
    for i, (clef, groups) in enumerate(lines):
        preview = lines[i+1][1][0][1][0] if i+1 < len(lines) else None
        answer.append(dict(clef=clef, groups=[(syllable, [place(n, clef) for n in notes])
                    for syllable, notes in groups], guide=place(preview, clef) if preview else None))
    return answer

if __name__ == "__main__":
    exercise = [("C2", [("Lu", ["C4", "D4"]), ("men", ["B3"])]),
                ("F3", [("no", ["E4", "D4"]), ("vum", ["C4"])])]
    result = score(exercise)
    assert result[0]["groups"] == [("Lu", [2, 3]), ("men", [1])]
    assert result[0]["guide"] == 4 and result[1]["guide"] is None
    assert result[1]["groups"] == [("no", [3, 2]), ("vum", [1])]
    print(json.dumps(result, ensure_ascii=False, indent=2))
