"""Four factual anchors published in yt-dlp issue 18127, no stream content."""
import json

PERIOD = 1 << 33
observed = [8151324480, 8589804480, 229888, 54949888]
unwrapped = [observed[0]]
for raw in observed[1:]:
    delta = (raw - unwrapped[-1] + PERIOD // 2) % PERIOD - PERIOD // 2
    unwrapped.append(unwrapped[-1] + delta)
start = unwrapped[-1] - unwrapped[0] + 740 * 90
end = unwrapped[-1] - unwrapped[0] + 2000 * 90
assert [start, end] == [(1371 * 4000 + 740) * 90, (1371 * 4000 + 2000) * 90]
print(json.dumps(dict(raw=observed, unwrapped=unwrapped, start_tick=start,
                      end_tick=end, wrong_linear_start=observed[-1]-observed[0]+740*90), indent=2))
