"""Offline acceptance, including reopening and raster-checking the actual export."""
import csv
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import pymupdf as pdf
from PIL import Image, ImageChops, ImageStat

import test_folio
from sample import numbered
from print_fixture import fixture, measure

ROOT = Path(__file__).resolve().parent


def run(*args, good=True):
    result = subprocess.run([sys.executable, '-B', str(ROOT/'gather.py'), *map(str, args)],
                            capture_output=True, text=True)
    if (result.returncode == 0) != good:
        raise AssertionError((args, result.returncode, result.stdout, result.stderr))
    return result


def page_image(page, clip=None):
    pix = page.get_pixmap(clip=clip, alpha=False)
    return Image.frombytes('RGB', (pix.width, pix.height), pix.samples)


def integration():
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        source = base/'original.pdf'
        with numbered(19) as doc:
            doc.save(source)
        result = base/'book'
        run('make', '--pdf', source, '--sheets', 4, '--out', result)
        run('check', result)
        with (result/'sheets.tsv').open() as stream:
            rows = list(csv.DictReader(stream, delimiter='\t'))
        assert [(r['left'], r['right']) for r in rows] == [
            ('12','1'),('2','11'),('10','3'),('4','9'),('8','5'),('6','7'),
            ('-','13'),('14','19'),('18','15'),('16','17')]
        with pdf.open(result/'print.pdf') as reopened:
            assert len(reopened) == 10
            for page, row in zip(reopened, rows):
                half = page.rect.width/2
                for index, side in enumerate(('left','right')):
                    box = pdf.Rect(half*index, 0, half*(index+1), page.rect.height)
                    text = page.get_text(clip=box)
                    if row[side] == '-':
                        assert not text and page_image(page, box).convert('L').getextrema() == (255,255)
                    else:
                        assert f'FOLIO {int(row[side]):02}' in text, (side, text)
        # Distinct marked corners make orientation and asymmetric cropping observable.
        rotated = base/'rotated.pdf'
        with pdf.open() as doc:
            for angle in (0,90,180,270):
                page = doc.new_page(width=236,height=340)
                page.draw_rect((8,5,223,333), color=None, fill=(1,.15,.1))
                page.draw_rect((50,63,147,141), color=None, fill=(.1,.7,.3))
                page.draw_circle((65,94),15,color=None,fill=(.1,.2,1))
                page.insert_text((56,124), 'North', fontsize=12)
                page.set_cropbox((39,52,213,300))
                page.set_rotation(angle)
            doc.save(rotated)
        run('make','--pdf',rotated,'--paper','letter','--out',base/'rot')
        with pdf.open(rotated) as original, pdf.open(base/'rot'/'print.pdf') as imposed:
            half = 396
            for page, sides in zip(imposed, [(4,1),(2,3)]):
                for side, number in enumerate(sides):
                    src = original[number-1]
                    scale = min(half/src.rect.width, 612/src.rect.height)
                    w,h = src.rect.width*scale, src.rect.height*scale
                    x,y = side*half+(half-w)/2, (612-h)/2
                    actual = page_image(page, pdf.Rect(x,y,x+w,y+h)).resize((100,100))
                    expected = page_image(src).resize((100,100))
                    diff = max(ImageStat.Stat(ImageChops.difference(actual,expected)).mean)
                    assert diff < 3, (number, diff)
        for args in (('--pdf',base/'absent'),('--pages',0),('--pages',3,'--sheets',0)):
            run('make',*args,'--out',base/'bad',good=False)
            assert not (base/'bad').exists()
        run('make','--pages',1,'--out',result,good=False)
        run('make','--pages',1,'--out',base/'one')
        run('check',base/'one')
        manifest = json.loads((result/'plan.json').read_text())
        manifest['gatherings'].reverse()
        (result/'plan.json').write_text(json.dumps(manifest))
        run('check',result,good=False)
        with (base/'one'/'print.pdf').open('ab') as stream:
            stream.write(b'changed')
        run('check',base/'one',good=False)
        # A second rendering engine checks paper appearance, separately from the manifest.
        flags = base/'flags.pdf'
        fixture(flags)
        job = base/'flags-job'
        run('make','--pdf',flags,'--paper','letter','--out',job)
        measured = measure(job/'print.pdf',base/'proof')
        assert sum(row['should_print'] for row in measured) == 8
        expected = {'printed':4, 'hidden':1, 'no_print':2, 'unknown_invisible':0}
        manifest = json.loads((job/'plan.json').read_text())
        assert manifest['print_objects']['FreeText'] == manifest['print_objects']['Widget'] == expected
        assert manifest['print_objects']['CustomMark']['unknown_invisible'] == 1
        run('check',job,'--source',flags)
        run('check',job,'--source',source,good=False)
        manifest['print_objects']['Widget']['printed'] = 5
        (job/'plan.json').write_text(json.dumps(manifest))
        assert '审查计数' in run('check',job,'--source',flags,good=False).stderr
        # An unfamiliar printable mark without the Invisible flag must be reported.
        with pdf.open(flags) as flagged:
            for xref in range(1,flagged.xref_length()):
                if flagged.xref_get_key(xref,'Subtype') == ('name','/CustomMark'):
                    flagged.xref_set_key(xref,'F','4')
            flagged.save(base/'unsupported.pdf')
        failed = run('make','--pdf',base/'unsupported.pdf','--out',base/'unsupported-job',good=False)
        assert 'CustomMark' in failed.stderr and not (base/'unsupported-job').exists()
    print('Paper preflight: Poppler verified 15 regions, 8 printed / 7 excluded; source hash, counts and unsupported type checked.')
    print('19-page PDF: 10 faces, 20 checked slots, 1 blank; four cropped orientations match original renders.')
    print('CLI: missing file, invalid sizes, overwrite, one-page job, reordered gatherings and changed PDF checked.')


if __name__ == '__main__':
    suite = unittest.defaultTestLoader.loadTestsFromModule(test_folio)
    if not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful():
        sys.exit(1)
    integration()
