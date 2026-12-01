"""Independently open the product of the published CLI and check every delivered tick."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from PIL import Image, PngImagePlugin

ROOT = Path(__file__).resolve().parent


def cli(*args, success=True):
    result = subprocess.run([sys.executable, str(ROOT/"tide.py"), *map(str, args)],
                            capture_output=True, text=True)
    assert (result.returncode == 0) == success, (args, result.stdout, result.stderr)
    return result


def inspect(score, output, expected_period):
    spec = json.loads(score.read_text())
    manifest = json.loads((output/"cycle.json").read_text())
    assert manifest["period_ticks"] == expected_period
    assert manifest["duration_cs"] == expected_period*spec["tick_cs"]
    with Image.open(score.parent/spec["image"]) as orig, Image.open(output/"loop.gif") as gif:
        assert gif.n_frames == expected_period and gif.info["loop"] == 0
        assert len(list((output/"frames").glob("*.png"))) == expected_period
        original_palette = orig.getpalette()
        indices = orig.tobytes()
        for t in range(expected_period):
            oracle = bytearray(original_palette)
            for b in spec["bands"]:
                width = b["last"]-b["first"]+1
                # Map each original entry to its destination. Independent of the exporter's slicing.
                for index in range(b["first"], b["last"]+1):
                    dest = b["first"]+(index-b["first"]+b["phase"]+t//b["every"]*b["step"])%width
                    oracle[3*dest:3*dest+3] = original_palette[3*index:3*index+3]
            with Image.open(output/"frames"/f"{t:04}.png") as frame:
                assert frame.mode == "P" and frame.tobytes() == indices
                assert frame.getpalette() == list(oracle)
                gif.seek(t)
                assert gif.info["duration"] == spec["tick_cs"]*10
                assert gif.convert("RGB").tobytes() == frame.convert("RGB").tobytes()


def main():
    base = ROOT/"examples"/"harbor.json"
    with tempfile.TemporaryDirectory() as tmp:
        wd = Path(tmp)
        cli("export",base,wd/"harbor")
        inspect(base, wd/"harbor",24)
        inspect(base, ROOT/"evidence"/"harbor",24)
        # Move the revision relative to the source, change speed and direction, then reopen it.
        rev = wd/"night-ferry.json"
        cli("band",base,rev,"潮纹","--step",-2,"--every",3,"--phase",-1)
        summary = json.loads(cli("show",rev).stdout)
        assert [b["period_ticks"] for b in summary["bands"]] == [12,12,12]
        cli("export",rev,wd/"night")
        inspect(rev,wd/"night",12)
        for t in (0,12,-12):
            cli("frame",rev,wd/f"{t}.png",t)
        for t in (12,-12):
            assert (wd/f"{t}.png").read_bytes() == (wd/"0.png").read_bytes()
        cli("band",base,wd/"bad.json","bad","--first",31,"--last",35,success=False)
        assert not (wd/"bad.json").exists()
        assert cli("band",base,rev,"潮纹","--step",0,success=False).returncode
        before = (wd/"night"/"loop.gif").read_bytes()
        cli("export",rev,wd/"night",success=False)
        assert (wd/"night"/"loop.gif").read_bytes() == before
        # New score with a visually stationary range plus duplicate palette entries and hold ticks.
        square = Image.frombytes("P",(3,2),bytes(range(6)))
        square.putpalette(bytes([10,10,10, 10,10,10, 60,60,60, 90,90,90, 12,90,50, 45,10,23]))
        square.save(wd/"six.png")
        cli("new",wd/"six.png",wd/"start.json","--title","six","--tick-cs",3)
        cli("band",wd/"start.json",wd/"a.json","hold","--first",0,"--last",1,"--every",5)
        cli("band",wd/"a.json",wd/"b.json","paused","--first",2,"--last",5,"--step",0,"--phase",1)
        cli("export",wd/"b.json",wd/"six")
        inspect(wd/"b.json",wd/"six",10)
        cli("band",wd/"a.json",wd/"long.json","hold","--every",5000)
        cli("export",wd/"long.json",wd/"too-many",success=False)
        assert not (wd/"too-many").exists()
        # A recipient can move the bundle, remove the external source, inspect it and re-export.
        origin = wd/"studio originals"
        origin.mkdir()
        shutil.copy(base,origin/"harbor.json")
        shutil.copy(base.with_suffix(".png"),origin/"harbor.png")
        original_package = wd/"handoff"
        cli("pack",origin/"harbor.json",original_package)
        delivery = wd/"接收 副本"
        original_package.rename(delivery)
        shutil.rmtree(origin)
        checked = json.loads(cli("check",delivery).stdout)
        assert checked["verified"] and checked["period_ticks"] == 24
        cli("export",delivery/"score.json",wd/"received")
        assert (wd/"received"/"loop.gif").read_bytes() == (wd/"harbor"/"loop.gif").read_bytes()
        # Source indexed pixels and palette can drift independently.
        with Image.open(delivery/"source.png") as img:
            src = img.copy()
        original_source = (delivery/"source.png").read_bytes()
        pal = src.getpalette()
        pal[0] ^= 1
        src.putpalette(pal)
        src.save(delivery/"source.png")
        err = cli("check",delivery,success=False).stderr
        assert "palette_sha256" in err and "index_sha256" not in err
        (delivery/"source.png").write_bytes(original_source)
        with Image.open(delivery/"source.png") as img:
            src = img.copy()
        src.putpixel((0,0),(src.getpixel((0,0))+1)%50)
        src.save(delivery/"source.png")
        err = cli("check",delivery,success=False).stderr
        assert "index_sha256" in err and "palette_sha256" not in err
        (delivery/"source.png").write_bytes(original_source)
        schedule = json.loads((delivery/"score.json").read_text())
        schedule["bands"][0]["phase"] += 1
        (delivery/"score.json").write_text(json.dumps(schedule))
        assert "score_sha256" in cli("check",delivery,success=False).stderr
        cli("pack",delivery/"score.json",wd/"revised")
        assert json.loads(cli("check",wd/"revised").stdout)["verified"]
        cli("pack",base,delivery,success=False)
        note = PngImagePlugin.PngInfo()
        note.add_text("comment", "artist note")
        note.add_text("Author", "studio")
        for w,h in [(4,2),(65535,1),(1,65535),(65536,1),(1,65536)]:
            item = f"{w}x{h}"
            src = Image.new("P",(w,h),1)
            src.putpalette(bytes([1,2,3,250,249,248]))
            src.save(wd/(item+".png"), pnginfo=note)
            project = wd/(item+".json")
            cli("new",wd/(item+".png"),project,"--title",item)
            cli("frame",project,wd/(item+"-preview.png"),0)
            with Image.open(wd/(item+"-preview.png")) as preview:
                assert preview.size == (w,h) and preview.convert("RGB").getpixel((0,0)) == (250,249,248)
            destination = wd/item
            if max(w,h) <= 65535:
                cli("export",project,destination)
                inspect(project,destination,1)
                assert b"artist note" not in (destination/"loop.gif").read_bytes()
            else:
                assert "65535" in cli("export",project,destination,success=False).stderr
                assert not destination.exists()
    print("OK relocated handoff after source deletion; exported GIF identical; isolated palette, index and score drift; repacked revision")
    print("OK annotated source normalized; GIF axis limits checked at 65535/65536 in each orientation; PNG previews retained")
    print("OK original: 24 × 80 ms; 360 × 202; every PNG index and palette, every GIF RGB tick and delay")
    print("OK reopened revision: reverse stride -2, three-tick hold and phase -1; 12 ticks, wrap ±12")
    print("OK six-color fixture: 10 visually identical ticks preserved; paused phase; overlap, output and cycle limits")


if __name__ == "__main__":
    main()
