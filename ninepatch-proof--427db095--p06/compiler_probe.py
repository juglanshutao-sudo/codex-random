"""Reproduce the handoff boundary against a real AAPT2 executable."""
import argparse
from pathlib import Path
import shutil
import subprocess
import tempfile

from PIL import Image

from aapt_compare import compare
from nineproof import BLACK, WHITE, export, load_source, parse_border


def boundary_image(w, h):
    image = Image.new("RGBA", (w+2, h+2), WHITE)
    for x in range(1, w, 2):
        image.putpixel((1+x, 0), BLACK)
    for y in range(h):
        if y % 2 or h == 1:
            image.putpixel((0, 1+y), BLACK)
    return image


def run(binary):
    exe = shutil.which(binary)
    if not exe:
        raise ValueError("supply the path to an installed AAPT2 executable")
    exe = Path(exe).resolve()
    version = subprocess.run([exe, "version"], capture_output=True, text=True, check=True)
    print((version.stdout or version.stderr).strip())
    for w, h in ((13, 13), (127, 1), (128, 1)):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            resource = root/"drawable-mdpi"/"grid.9.png"
            resource.parent.mkdir()
            boundary_image(w, h).save(resource)
            (root/"out").mkdir()
            tool = subprocess.run([exe, "compile", "-o", "out", "drawable-mdpi/grid.9.png"],
                                  cwd=root, capture_output=True, text=True, timeout=60)
            try:
                report = export(resource, [(w, h)], root/"proof", exe)
                status = f'OK: compiled {report["compiler_check"]["geometry"]["region_count"]} cells'
            except ValueError as exc:
                status = str(exc)
            expected = w * h <= 127
            print(f"{w} x {h} | AAPT2 exit {tool.returncode} | {status}")
            if tool.returncode:
                print(tool.stderr.replace(str(root)+"/", "").strip())
            assert (tool.returncode == 0) == expected
            assert status.startswith("OK:") == expected
            assert (root/"proof").exists() == expected

    real = Path(__file__).resolve().parent / "samples/btn_default_normal.9.png"
    geometry = parse_border(load_source(real))
    actual = compare(exe, real, geometry)
    print(f'AOSP button | {actual["geometry"]}')
    geometry["padding_ltrb"] = [10, 7, 11, 11]  # intentional left-padding error
    try:
        compare(exe, real, geometry)
    except ValueError as exc:
        assert "geometry mismatch for padding_ltrb" in str(exc)
        print(f"Changed proof left padding by -1 px | {exc}")
    else:
        raise AssertionError("missed 1 px compiler disagreement")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("executable")
    run(parser.parse_args().executable)
