"""V0 experiment: component suffixes, ambiguity and longest mapping."""
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from paths import Inventory, mapped_target, old_path

with TemporaryDirectory() as tmp:
    root = Path(tmp)
    for name in ("east/card.PNG", "west/card.png", "west/bumper.mp4"):
        f = root / name
        f.parent.mkdir(exist_ok=True)
        f.touch()
    inv = Inventory([root])
    probes = [(r"D:\Studio\WEST\card.png", 2, 1),
              (r"\\archive\studio\Lost\card.png", 1, 2),
              ("/Studio/Lost/card.PNG", 1, 1)]
    for source, length, count in probes:
        score, matches = inv.candidates(old_path(source))
        assert score == length and len(matches) == count
        print(source, score, [str(p.relative_to(root)) for p in matches])
    chosen = mapped_target(old_path(r"D:\SHOW\ads\bumper.mp4"),
                           [(old_path(r"d:\show"), root / "east"),
                            (old_path(r"d:\show\ads"), root / "west")])
    assert inv.verified(chosen)
    print("longest verified mapping", chosen.relative_to(root))
