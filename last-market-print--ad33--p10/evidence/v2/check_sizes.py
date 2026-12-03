"""Read the visible output before and after a white paper margin and white overlay."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

import fitz

ROOT=Path(__file__).resolve().parents[2]
rows=[]
with TemporaryDirectory(dir=ROOT) as temp:
    for scale in (1,2,3,4):
        folder=Path(temp)/str(scale)
        cli=[sys.executable,'-B',str(ROOT/'print.py')]
        args=['--out',str(folder)]
        subprocess.run(cli+['render','--scale',str(scale)]+args,check=True,capture_output=True)
        pdf_path=folder/'last-market.pdf'
        with fitz.open(pdf_path) as d:
            d[0].draw_rect(fitz.Rect(1,1,30,30),fill=(1,1,1),color=None)
            d.saveIncr()
        positive=subprocess.run(cli+['verify']+args,capture_output=True,text=True)
        with fitz.open(pdf_path) as d:
            d[0].draw_rect(d[0].rect,fill=(1,1,1),color=None)
            d.saveIncr()
        covered=subprocess.run(cli+['verify']+args,capture_output=True,text=True)
        assert positive.returncode == 0 and covered.returncode == 2
        rows.append({'scale':scale, 'visible_dpi':json.loads(positive.stdout)['visible_pdf_dpi'],
                     'white_margin_exit':positive.returncode,'fully_covered_exit':covered.returncode,
                     'fully_covered_detail':covered.stderr.strip()})
print(json.dumps(rows,indent=2))
