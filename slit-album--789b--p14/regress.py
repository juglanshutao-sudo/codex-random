"""Exercise public CLIs with partial periods and intentional bad inputs."""
import json
import csv
import fitz
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from PIL import Image,ImageDraw

ROOT=Path(__file__).resolve().parent

def call(tool,*args,code=0):
    proc=subprocess.run([sys.executable,str(ROOT/tool),*map(str,args)],capture_output=True,text=True)
    if proc.returncode!=code:
        raise RuntimeError(proc.stdout+proc.stderr)
    return proc

with TemporaryDirectory() as temp:
    d=Path(temp)
    # Four numbered/colored, partly transparent frames; resized on intake.
    for i,color in enumerate(['#af2317','#21633c','#182f9c','#b76b20']):
        im=Image.new('RGBA',(129,65),color)
        p=ImageDraw.Draw(im)
        p.rectangle((0,0,18,12),fill=(0,0,0,0))
        p.text((53,20),str(i+1),fill='white')
        im.save(d/f'{i}.png')
    spec={'title':'W'*36,'width_mm':33,'slit_mm':.5,'pixels_per_mm':6,
          'frames':[f'{i}.png' for i in range(4)]}
    cfg=d/'spec.json'
    cfg.write_text(json.dumps(spec))
    call('album.py',cfg,d/'edition')
    call('proof.py',cfg,d/'edition',d/'proof')
    report=json.loads((d/'proof/proof.json').read_text())
    for sheet in ("paper.pdf", "film.pdf"):
        with fitz.open(d/"edition"/sheet) as document:
            assert "W"*36 in document[0].get_text()
            area = document[0].search_for("W"*36)[0]
            assert area.x1 <= 191.01*72/25.4
    with (d/"proof/registration.csv").open() as file:
        sweep = list(csv.DictReader(file))
    assert len(sweep) == 60
    for row in sweep:
        if float(row["film_scale"]) == 1 and float(row["offset_mm"]) == 0:
            assert float(row["off_phase_fraction"]) < 0.0001
    visible=[r['visible_columns'] for r in report['phase_results']]
    assert visible==[51,51,48,48,51] and sum(visible[:-1])==198
    assert all(r['source_pixel_mismatches']==0 for r in report['phase_results'])
    with Image.open(d/'proof/cycle.gif') as gif:
        assert gif.n_frames==4
    print('partial period, RGBA, resample, phase tags and GIF reopen:',visible)
    call('album.py',cfg,d/'edition',code=2)
    for patch in [{'slit_mm':.28},{'frames':['0.png']},{'width_mm':180},
                  {'frames':['0.png','missing.png']},{'pixels_per_mm':'NaN'}]:
        cfg.write_text(json.dumps(spec|patch))
        call('album.py',cfg,d/'rejected',code=2)
        assert not (d/'rejected').exists()
    Image.new('RGB',(22,16)).save(d/'other.png')
    cfg.write_text(json.dumps(spec|{'frames':['0.png','other.png']}))
    call('album.py',cfg,d/'rejected',code=2)
    # Correct the recipe, keep the output path, and publish a valid second edition.
    cfg.write_text(json.dumps(spec))
    call('album.py',cfg,d/'rejected')
    with (d/'edition/film.pdf').open('ab') as f:
        f.write(b'\nEDIT')
    call('proof.py',cfg,d/'edition',d/'badproof',code=2)
    assert not (d/'badproof').exists()
    print('invalid recipes, unequal sizes, refused overwrite, repaired retry and changed-PDF rejection passed')
