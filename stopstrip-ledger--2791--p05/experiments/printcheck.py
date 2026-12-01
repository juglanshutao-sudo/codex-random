"""Optional print proof. Requires Inkscape and Poppler CLI binaries, no Python packages."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def run(*cmd, env=None):
    return subprocess.run(cmd, check=True, capture_output=True, env=env).stdout


with tempfile.TemporaryDirectory() as folder:
    temp = Path(folder)
    env = {**os.environ, 'XDG_CONFIG_HOME': folder, 'XDG_CACHE_HOME': folder}
    for bands in (7, 12):
        plan = temp / f'{bands}.json'
        svg = temp / f'{bands}.svg'
        pdf = temp / f'{bands}.pdf'
        run(sys.executable, ROOT/'stopstrip.py', 'plan', '--base','8','--step','1/3',
            '--bands',str(bands),'--out',plan)
        run(sys.executable, ROOT/'stopstrip.py', 'card',plan,'--out',svg)
        run('inkscape',svg,f'--export-filename={pdf}',env=env)
        info = run('pdfinfo',pdf).decode()
        size = next(line for line in info.splitlines() if line.startswith('Page size:'))
        pages = next(line for line in info.splitlines() if line.startswith('Pages:'))
        assert '(A4)' in size and pages.split()[-1] == '1'
        text = run('pdftotext',pdf,'-').decode()
        assert all(x in text for x in ('After processing','Burst s','Stopstrip'))
        # Rasterize at 4 pixels per mm. Sample the middle of each physical mask cell.
        run('pdftoppm','-scale-to-x','840','-scale-to-y','1188','-gray','-singlefile',
            pdf,temp/'render')
        data = (temp/'render.pgm').read_bytes()
        fmt, dims, depth, pixels = data.split(b'\n',3)
        assert (fmt,dims,depth)==(b'P5',b'840 1188',b'255')
        for row in range(bands):
            y = round((92 + (row+.5)*min(18,145/bands))*4)
            for col in range(bands):
                x = round((25 + (col+.5)*42/bands)*4)
                actual = pixels[y*840+x]
                assert (actual < 100 if col < row else actual > 240), (row,col,actual)
        print(f'{bands} bands: {pages.strip()}, {size.strip()}, {bands**2} mask cells match.')
