"""V0: retain two distinct identical statements displayed on different rows."""
windows = [["Ready?"], ["Ready?", "Go!"], ["Go!", "Go!"], ["Go!", "Finished."]]
previous = []
result = []
for block in windows:
    matches = [n for n in range(1, min(len(previous), len(block)) + 1)
               if previous[-n:] == block[:n]]
    retained = max(matches, default=0)
    result.extend(block[retained:])
    print(f"retained {retained}, added {block[retained:]}")
    previous = block
assert result == ["Ready?", "Go!", "Go!", "Finished."]
print("transcript:", " / ".join(result))
