"""Public CLI checks of HarfBuzz values, nonlinear axis mapping and collection selection."""
from pathlib import Path
import json
import subprocess
import sys
from tempfile import TemporaryDirectory

from fontTools.ttLib import TTCollection, TTFont

ROOT = Path(__file__).resolve().parents[1]
SAMPLES = ROOT / 'samples'


def run(font, *args, code=0):
    result = subprocess.run([sys.executable, str(ROOT / 'caret_folio.py'), str(font), *args],
                            capture_output=True, text=True, check=False)
    assert result.returncode == code, (result.stdout, result.stderr)
    return result.stdout


def read(font, glyph, direction, *args):
    return json.loads(run(font, '--format', 'json', '--glyph', glyph, '--harfbuzz', direction, *args))


with TemporaryDirectory() as directory:
    tmp = Path(directory)
    proof = SAMPLES / 'AxisProof.ttf'
    latin = SAMPLES / 'NotoSans-Regular.ttf'
    arabic = SAMPLES / 'NotoSansArabic-Regular.ttf'
    rebuilt = tmp / 'rebuild.ttf'
    subprocess.run([sys.executable, str(SAMPLES / 'build_axis_proof.py'), str(rebuilt)], check=True)
    assert rebuilt.read_bytes() == proof.read_bytes()
    latin_report = read(latin, 'f_f_i', 'ltr')
    row = latin_report['rows'][0]
    assert row['harfbuzz'] == {'comparison': 'matches-design', 'positions': [315, 631]}
    print(f"HarfBuzz {latin_report['harfbuzz']['version']}; LTR Noto Sans f_f_i: [315, 631] du.")
    arabic_report = read(arabic, 'uniFDF2', 'rtl')
    rtl = arabic_report['rows'][0]
    assert rtl['harfbuzz'] == {'comparison': 'matches-design', 'positions': [-322, 0, 963]}
    assert 'ambiguous-count' in rtl['findings']
    print('RTL Noto Sans Arabic uniFDF2: [-322, 0, 963] du; source ambiguity retained.')

    collection = TTCollection()
    collection.fonts = [TTFont(latin), TTFont(arabic)]
    path = tmp / 'two.ttc'
    collection.save(path)
    collection.close()
    assert read(path, 'uniFDF2', 'rtl', '--face', '1')['rows'] == arabic_report['rows']

    for weight, expected in [(None, 300), (100, 300), (400, 300), (650, 360), (900, 380)]:
        args = ['--axis', f'wght={weight}'] if weight is not None else []
        data = read(proof, 'fi', 'ltr', *args)
        assert data['rows'][0]['carets'][0]['design_coordinate'] == 300
        assert data['rows'][0]['harfbuzz'] == {'comparison': 'count-matches', 'positions': [expected]}
        assert data['harfbuzz']['axes'] == {'wght': weight if weight is not None else 400}
        print(f'AxisProof wght={weight if weight is not None else "default"} -> {expected} du.')
    for direction in ['ttb', 'btt']:
        vertical = read(proof, 'fi', direction, '--axis', 'wght=650')
        assert vertical['harfbuzz']['direction'] == direction
        assert vertical['rows'][0]['harfbuzz']['positions'] == [360]

    path = tmp / 'out.json'
    run(proof, '--glyph', 'fi', '--harfbuzz', 'ltr', '--axis', 'wght=650', '--format', 'json', '-o', str(path))
    assert json.loads(path.read_text()) == read(proof, 'fi', 'ltr', '--axis', 'wght=650')
    before = path.read_bytes()
    for args in [('--axis', 'wght=500'), ('--harfbuzz', 'ltr', '--axis', 'XXXX=400'),
                 ('--harfbuzz', 'ltr', '--axis', 'wght=3000'), ('--harfbuzz', 'ltr', '--axis', 'wght=nan'),
                 ('--harfbuzz', 'ltr', '--axis', 'wght=400', '--axis', 'wght=500')]:
        run(proof, *args, '-o', str(path), code=2)
        assert path.read_bytes() == before
    print('TTB/BTT, TTC face 1, original fixture byte rebuild, JSON reopen and five axis failures checked.')
