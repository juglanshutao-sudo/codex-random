"""Optional cross-editor check. Requires gimp-console 3 with python-fu-eval."""
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from PIL import Image, ImageChops

root = Path(__file__).resolve().parents[1]
with TemporaryDirectory() as temp:
    workspace = Path(temp)
    env = dict(os.environ, XDG_CONFIG_HOME=str(workspace/"config"),
               XDG_CACHE_HOME=str(workspace/"cache"), XDG_DATA_HOME=str(workspace/"data"),
               ORA_SOURCE=str(root/"examples/harbor.ora"), ORA_PNG=str(workspace/"gimp.png"))
    code = """import os
from gi.repository import Gio
img = Gimp.file_load(Gimp.RunMode.NONINTERACTIVE, Gio.File.new_for_path(os.environ['ORA_SOURCE']))
print('Root layer names:', [layer.get_name() for layer in img.get_layers()])
assert Gimp.file_save(Gimp.RunMode.NONINTERACTIVE, img, Gio.File.new_for_path(os.environ['ORA_PNG']))
"""
    command = ["gimp-console", "-nidf", "--batch-interpreter=python-fu-eval", "-b", code, "--quit"]
    editor = subprocess.run(command, capture_output=True, text=True, env=env, timeout=90)
    if editor.returncode or not (workspace/"gimp.png").exists():
        sys.exit(editor.stdout + editor.stderr)
    result = subprocess.run([sys.executable, root/"ora_proof.py",env["ORA_SOURCE"],workspace/"result"],
                            check=True, capture_output=True, text=True)
    print(subprocess.check_output(["gimp-console","--version"],text=True).strip())
    print(editor.stdout.strip())
    print("Embedded preview:", json.loads(result.stdout))
    with Image.open(workspace/"gimp.png") as gimp, Image.open(workspace/"result/composite.png") as own:
        actual = gimp.convert("RGBA")
        assert actual.size == own.size
        extent = ImageChops.difference(actual, own).getbbox(alpha_only=False)
        print("Reopened and exported by GIMP:", own.size, "RGBA difference bounds:", extent)
        assert extent is None
