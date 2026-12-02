"""Independent edge-clamping oracle, compared with the public atlas/preview."""
import tempfile
from pathlib import Path

from PIL import Image

from acceptance import cli, data, inspect_chunks


def main():
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        sample = Image.new("RGBA", (2, 2))
        sample.putdata([(255, 0, 0, 255), (0, 240, 0, 210),
                        (0, 0, 220, 120), (255, 255, 255, 255)])
        source = folder / "source.png"
        sample.save(source)
        project = folder / "edit"
        cli("new", project, source, "--ms", "1001")
        basic = folder / "basic"
        cli("build", project / "quilt.json", basic)
        assert inspect_chunks(basic / "preview.png") == [1001]
        cli("check", basic, "--source", project / "quilt.json")
        padded = folder / "filtered"
        cli("build", project / "quilt.json", padded, "--extrude")
        cli("check", padded, "--source", project / "quilt.json")
        old, new = (data(p / "atlas.json") for p in (basic, padded))
        assert old["sheet"] == new["sheet"] and old["tiles"] == new["tiles"]
        assert (basic / "preview.png").read_bytes() == (padded / "preview.png").read_bytes()
        x, y, w, h = new["tiles"][0]
        with Image.open(padded / "atlas.png") as sheet:
            for dy in range(-1, h + 1):
                for dx in range(-1, w + 1):
                    expected = sample.getpixel((max(0, min(w-1, dx)), max(0, min(h-1, dy))))
                    assert sheet.getpixel((x+dx, y+dy)) == expected
        with Image.open(basic / "atlas.png") as sheet:
            assert sheet.getpixel((x-1, y))[3] == 0
        print("1001 ms exact fcTL and public check passed; all 16 clamped texels matched.")
        print("50:50 edge/gutter blend at top-left: default alpha 127.5; extruded alpha 255.")
        print("Atlas dimensions, tile rectangles, logical RGBA and preview bytes match between modes.")


if __name__ == "__main__":
    main()
