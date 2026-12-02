"""Register and resolve the shipped font in a disposable Fontconfig installation."""
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.sax.saxutils import escape
import os, shutil, subprocess
from PIL import ImageFont

ROOT = Path(__file__).resolve().parents[1]
with TemporaryDirectory() as d:
    base = Path(d)
    family = base/'fonts'
    family.mkdir()
    installed = family/'MeterType-Variable.ttf'
    shutil.copyfile(ROOT/'fonts'/installed.name, installed)
    cfg = base/'fonts.conf'
    cfg.write_text(f'<fontconfig><dir>{escape(str(family))}</dir><cachedir>{escape(str(base/"cache"))}</cachedir></fontconfig>')
    env = {**os.environ, 'FONTCONFIG_FILE':str(cfg)}
    subprocess.run(['fc-cache','-f',str(family)],env=env,check=True)
    match = subprocess.check_output(['fc-match','-f','%{file}','Meter Type'],env=env,text=True)
    assert Path(match).samefile(installed)
    named=ImageFont.truetype(match,96)
    assert named.getname()==('Meter Type','Gauge')
    print(f'Fontconfig installed and resolved {installed.name}, FreeType family/style {named.getname()}, axes {named.get_variation_axes()}.')
