"""Rebuild an eight-phrase, five-script release audit from the bundled DejaVu font."""
import argparse
import gzip
import hashlib
import json
import logging
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from fontTools import subset
from fontTools.ttLib import TTFont

from audit import load_rows

HERE = Path(__file__).resolve().parent
EXAMPLE = HERE/'examples/release'
CORPUS = EXAMPLE/'checkout.tsv'


def make_candidate(source, output, blocked_features):
    with TTFont(source, recalcTimestamp=False) as font:
        options = subset.Options()
        options.notdef_outline = True
        all_tags = {r.FeatureTag for tag in ('GSUB','GPOS') if tag in font
                    for r in font[tag].table.FeatureList.FeatureRecord}
        options.layout_features = sorted(all_tags - set(blocked_features))
        worker = subset.Subsetter(options=options)
        worker.populate(text=''.join(r['text'] for r in load_rows(CORPUS)))
        worker.subset(font)
        # Retain upstream copyright; use a distinct release family for these derivatives.
        for record in font['name'].names:
            value = {1:'Glyph Proof Release Study', 3:'GlyphProofReleaseStudy-Regular',
                     4:'Glyph Proof Release Study Regular', 6:'GlyphProofReleaseStudy-Regular',
                     16:'Glyph Proof Release Study'}.get(record.nameID)
            if value:
                record.string = value.encode(record.getEncoding())
        font.flavor = 'woff'
        font.save(output)


def experiment(output):
    if output.exists():
        raise ValueError(f'choose a fresh output directory: {output}')
    with TemporaryDirectory(dir=output.parent) as temp:
        root=Path(temp)/'release'
        root.mkdir()
        source=root/'DejaVuSans.ttf'
        source.write_bytes(gzip.decompress((EXAMPLE/'DejaVuSans.ttf.gz').read_bytes()))
        results={}
        for key, drop in [('retained',()),('without-liga',('liga',)),
                          ('without-marks',('mark','mkmk')),('without-liga-marks',('liga','mark','mkmk'))]:
            candidate=root/(key+'.woff')
            make_candidate(source,candidate,drop)
            proof=root/key
            cmd=[sys.executable,'-B',str(HERE/'audit.py'),str(source),str(candidate),str(CORPUS),str(proof)]
            cli=subprocess.run(cmd,capture_output=True,text=True)
            if cli.returncode not in (0,1) or not (proof/'report.json').is_file():
                raise RuntimeError(f'{key}: {cli.stderr}')
            report=json.loads((proof/'report.json').read_bytes())
            rows=report['rows']
            results[key]=dict(exit=cli.returncode,removed=drop,bytes=candidate.stat().st_size,
                              glyphs=report['candidate']['glyphs'],sha256=report['candidate']['sha256'],
                              blocked={r['id']:r['differences'] for r in rows if r['differences']},
                              total=len(rows))
        def blocked(key):
            return set(results[key]['blocked'])
        expected_liga={'office-heading'}
        expected_marks={'stacked-accent','arabic-office','hebrew-greeting'}
        assert not blocked('retained'), results['retained']
        assert blocked('without-liga')==expected_liga, results['without-liga']
        assert blocked('without-marks')==expected_marks,results['without-marks']
        assert blocked('without-liga-marks')==expected_liga|expected_marks,results['without-liga-marks']
        summary={'source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),
                 'source_bytes':source.stat().st_size,'source_glyphs':report['source']['glyphs'],
                 'source_version':'DejaVu Sans 2.37','harfbuzz':report['harfbuzz'],
                 'fonttools':report['fonttools'],'runs':results}
        (root/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
        root.rename(output)
    return summary


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('output',type=Path)
    args=ap.parse_args()
    logging.getLogger('fontTools.subset').setLevel(logging.ERROR)
    try:
        result=experiment(args.output)
    except (OSError,ValueError) as err:
        ap.exit(2,f'{err}\n')
    for key,run in result['runs'].items():
        ids=', '.join(run['blocked']) or '—'
        print(f"{key}: {run['total']} phrases, {len(run['blocked'])} blocked ({ids}); audit exit {run['exit']}")
