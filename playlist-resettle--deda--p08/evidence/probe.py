"""V0: compare basename-only matching against directory evidence."""
from pathlib import PureWindowsPath

library = ["Studio/Day/intro.wav", "Concert/Day/intro.wav", "Concert/Night/intro.wav"]
for source in [r"D:\lost\Concert\Day\intro.wav", "orphan/Day/intro.wav", "intro.wav"]:
    wanted = PureWindowsPath(source).parts
    scores = []
    for path in library:
        depth = 0
        for a, b in zip(reversed(wanted), reversed(path.split("/"))):
            if a.casefold() != b.casefold():
                break
            depth += 1
        scores.append(depth)
    best = max(scores)
    print(source, "basename candidates:", len(library), "depth:", best,
          "finalists:", [p for p, s in zip(library, scores) if s == best])
