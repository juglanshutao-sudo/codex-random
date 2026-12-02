"""Paper rehearsal spike. Can unequal clauses end on one audible pickup?"""
from itertools import accumulate

# Entries consume beats; a wordless beat separates pickup and answer.
keeper = [("锅口结了一层白。", 4), ("拿布来。", 2)]
guest = [("我袖口伸出一条白。", 4)]
end = max(sum(n for _, n in track) for track in (keeper, guest))
for name, track in (("店", keeper), ("客", guest)):
    length = sum(n for _, n in track)
    if length < end:
        track.append(("休", end - length))
    track += [("发：摁住" if name == "客" else "听：摁住", 2), ("吸", 1), ("合：这里。", 2)]
    starts = [1, *accumulate(n for _, n in track)]
    print(name, list(zip([1] + [v + 1 for v in starts[1:-1]], track)))
    assert sum(n for _, n in track[:-1]) == 9
print("Both mouths reach the shared line at beat 10. One part needs a two-beat rest.")
