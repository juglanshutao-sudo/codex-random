"""Exercise one glyph with both a Latin Unicode mapping and a private-use alias."""
import json
import tempfile
from pathlib import Path
from fontTools.ttLib import TTFont
import markseat as app
from markseat_model import collect

ROOT=Path(__file__).resolve().parent


def add_alias(source, output):
    font=TTFont(source,recalcTimestamp=False)
    for table in font['cmap'].tables:
        if table.isUnicode() and table.format in (4,12):
            table.cmap[0xE123]='q'
    font.save(output)


def run():
    with tempfile.TemporaryDirectory(dir=ROOT) as temp:
        root=Path(temp)
        fontfile=root/'source.ttf'
        add_alias(ROOT/'examples/NotoSans-Regular.ttf',fontfile)
        labeled=TTFont(fontfile)
        names=[r['glyph'] for r in collect(labeled,app.mark_table(labeled))]
        counts=names.count('q')
        if counts!=1:
            raise AssertionError(f'q with a PUA alias has {counts} training rows; expected one')
        add_alias(ROOT/'evidence/run/workfont.ttf',fontfile)
        app.train(fontfile,root/'model')
        rows=app.suggest(fontfile,root/'model/model.json.gz',['q'],root/'review')
        assert rows[0]['codepoint']=='U+0071'
        proposal=root/'review/proposal.json'
        decisions=app.read(root/'review/decisions.json')
        decisions['decisions']=[{'glyph':'q','action':'correct','xy':[323,537]}]
        app.write_json(root/'decisions.json',decisions)
        checked=app.publish(fontfile,proposal,root/'decisions.json',root/'proof')
        assert checked['q']['codepoint']=='U+0071'
        proof=TTFont(root/'proof/proof.ttf')
        cmap=proof.getBestCmap()
        assert cmap[0x71]==cmap[0xE123]=='q'
        return dict(labeled_q_rows=counts,proposal_codepoint=rows[0]['codepoint'],
                    proof_mappings={f'U+{k:04X}':cmap[k] for k in (0x71,0xE123)},
                    verified=checked['q'],proof_sha256=app.digest(root/'proof/proof.ttf'))

if __name__=='__main__':
    print(json.dumps(run(),indent=2))
