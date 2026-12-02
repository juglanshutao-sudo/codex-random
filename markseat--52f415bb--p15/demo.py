"""Run the closed-loop example, including a failed edit, correction, and +37 unit check."""
import argparse
from pathlib import Path
from fontTools.ttLib import TTFont
import markseat as m
from fontio_local import rename_proof

EXAMPLES=Path(__file__).parent/'examples'


def run(folder):
    with m.fresh_dir(folder) as out:
        source=out/'workfont.ttf'
        donor=EXAMPLES/'NotoSans-Regular.ttf'
        original=m.digest(donor)
        f=TTFont(donor,recalcTimestamp=False)
        tab=m.mark_table(f)
        sub=f['GPOS'].table.LookupList.Lookup[tab['lookup']].SubTable[tab['subtable']]
        for glyph in ('q','F','J'):
            sub.BaseArray.BaseRecord[sub.BaseCoverage.glyphs.index(glyph)].BaseAnchor[tab['class']]=None
        rename_proof(f,'Markseat Workshop')
        f.save(source)
        before=m.digest(source)
        evaluation=m.train(source,out/'training',EXAMPLES/'NotoSerif-Regular.ttf')
        model=out/'training/model.json.gz'
        rows=m.suggest(source,model,['q','F','J'],out/'review')
        prop=out/'review/proposal.json'
        decpath=out/'review/decisions.json'
        dec=m.read(decpath)
        pred=rows[0]['suggested']
        dec['decisions']=[dict(glyph='q',action='correct',xy=[pred[0]+37,pred[1]]),
                          dict(glyph='F',action='accept'),dict(glyph='J',action='skip')]
        m.write_json(out/'decisions.json',dec)
        bad=dict(dec,decisions=[dict(glyph='q',action='correct',xy=[99999,0])]+dec['decisions'][1:])
        m.write_json(out/'invalid.json',bad)
        try:
            m.publish(source,prop,out/'invalid.json',out/'invalid-output')
            raise AssertionError('bad coordinate accepted')
        except ValueError as e:
            recovery=str(e)
        if (out/'invalid-output').exists():
            raise AssertionError('invalid edit left partial proof')
        checks=m.publish(source,prop,out/'decisions.json',out/'final')
        first=dict(dec,decisions=[dict(glyph='q',action='accept')]+dec['decisions'][1:])
        m.write_json(out/'as-predicted.json',first)
        prior=m.publish(source,prop,out/'as-predicted.json',out/'before')
        geo=dict(dec,decisions=[dict(glyph='q',action='geometry')]+dec['decisions'][1:])
        m.write_json(out/'geometry.json',geo)
        m.publish(source,prop,out/'geometry.json',out/'geometric')
        delta=checks['q']['shaped'][1]['dx']-prior['q']['shaped'][1]['dx']
        assert delta==37 and checks['q']['shaped'][1]['dy']==prior['q']['shaped'][1]['dy']
        assert checks['F']==prior['F'] and 'J' not in checks
        assert original==m.digest(donor) and before==m.digest(source)
        summary=dict(heldout=evaluation,cross_style=m.read(out/'training/style-summary.json'),
                     q_suggested=pred,q_corrected=checks['q']['reopened'],actual_dx_change=delta,
                     unchanged_F=checks['F']==prior['F'],skipped_J='J' not in checks,
                     rejected=recovery,original_sha256=original,workfont_sha256=before,
                     source_unchanged=True)
        m.write_json(out/'demo.json',summary)
        print(m.json.dumps(summary,indent=2))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('new_directory')
    run(p.parse_args().new_directory)
