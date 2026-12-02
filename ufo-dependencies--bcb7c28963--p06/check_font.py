"""Integration check with a local TrueType font, using a UFOWriter-generated source."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace

from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.ttLib import TTFont
from fontTools.ufoLib import UFOReader, UFOWriter


def check(font_path, codepoints):
    with TemporaryDirectory() as temp, TTFont(font_path) as binary:
        source, out = Path(temp) / "source.ufo", Path(temp) / "result.ufo"
        outlines = binary["glyf"]
        cmap = binary.getBestCmap()
        roots = [cmap[cp] for cp in codepoints]
        # Compute the expected set using binary glyf components before creating any UFO.
        todo, expected = roots.copy(), set()
        while todo:
            current = todo.pop()
            if current not in expected:
                expected.add(current)
                todo.extend(outlines[current].getComponentNames(outlines))
        spare = next((name for name in binary.getGlyphOrder() if name not in expected), None)
        members = expected | ({spare} if spare else set())
        drawings = binary.getGlyphSet()
        with UFOWriter(source, formatVersion=3) as writer:
            writer.writeInfo(SimpleNamespace(unitsPerEm=binary["head"].unitsPerEm))
            glyphs = writer.getGlyphSet()
            for name in sorted(members):
                glyph = drawings[name]
                glyphs.writeGlyph(name, SimpleNamespace(width=glyph.width), glyph.drawPoints)
            glyphs.writeContents()
            writer.writeLayerContents()
        command = [sys.executable, str(Path(__file__).with_name("ufo_deps.py")),
                   "pack", str(source), *roots, "--output", str(out)]
        result = json.loads(subprocess.run(command, check=True, capture_output=True).stdout)
        with UFOReader(source) as original, UFOReader(out) as handoff:
            before, after = original.getGlyphSet(), handoff.getGlyphSet()
            if set(after.keys()) != expected:
                raise RuntimeError("UFO subset differs from expected TrueType component closure")
            for name in roots:
                drawings_before = DecomposingRecordingPen(before)
                drawings_after = DecomposingRecordingPen(after)
                before[name].draw(drawings_before)
                after[name].draw(drawings_after)
                if drawings_before.value != drawings_after.value or not drawings_after.value:
                    raise RuntimeError(f"decomposed drawings differ or are empty: {name}")
        return {"binary": font_path.name, "binary_sha256": hashlib.sha256(font_path.read_bytes()).hexdigest(),
                "codepoints": [f"U+{cp:04X}" for cp in codepoints], "roots": roots,
                "reachable": sorted(expected), "omitted_glyph": spare,
                "component_occurrences": result["component_occurrences"],
                "identical_decomposed_drawings": len(roots)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("font", type=Path)
    parser.add_argument("codepoint", nargs="+", help="hexadecimal Unicode code points, e.g. 1EA4 00C1")
    args = parser.parse_args()
    print(json.dumps(check(args.font, [int(x, 16) for x in args.codepoint]), indent=2))
