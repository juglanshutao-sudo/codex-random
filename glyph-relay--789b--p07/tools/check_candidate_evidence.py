"""Check the saved-report trust boundary without requiring the original font for inspection."""
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]

def cli(*args):
    return subprocess.run([sys.executable,str(ROOT/'glyph_relay.py'),*map(str,args)],capture_output=True,text=True)

def main():
    with TemporaryDirectory() as folder:
        root = Path(folder)
        text, report = root/'input',root/'report.json'
        text.write_bytes('AA♥️👩‍🔬\n\ufe0f東e\u0301♥'.encode())
        audit=cli('audit','--text',text,'--font',ROOT/'examples/fonts/Dispatch.ttf',
                  '--font',ROOT/'examples/fonts/Signals.ttf','--out',report)
        assert audit.returncode==0,audit.stderr
        original=json.loads(report.read_bytes())
        # index 2 UVS, 3 ZWJ, 4 layout, 5 lone VS, 6 missing and 7 split evidence.
        assert [r['text'] for r in original['clusters']] == ['A','A','♥️','👩‍🔬','\n','\ufe0f','東','e\u0301','♥']
        checks = [
            (0,0,'covered',0,{'code':'U+4E00','gid':0},'one ordered'),
            (0,0,'covered',0,{'gid':0},'gid invalid'),
            (0,0,'covered',0,{'gid':True},'gid invalid'),
            (1,0,'covered',0,{'gid':35},'conflicting'),
            (0,0,'covered',0,{'via':'cmap14-default'},'via invalid'),
            (2,1,'covered',0,{'code':'U+2665'},'one ordered'),
            (2,1,'covered',0,{'via':'base-cmap'},'via invalid'),
            (2,0,'gaps',0,{'reason':'no-glyph'},'reason invalid'),
            (5,0,'gaps',0,{'reason':'variation-unmapped'},'reason invalid'),
            (6,0,'gaps',0,{'code':'U+0041'},'one ordered'),
            (7,0,'gaps',0,{'code':'U+0065'},'one ordered'),
        ]
        def reject(change, reason):
            report.write_text(json.dumps(change),encoding='utf8')
            result=cli('inspect',report,'--cluster',0)
            assert result.returncode==2 and result.stdout=='' and reason in result.stderr, result
        for ri,fi,field,ei,patch,reason in checks:
            changed=deepcopy(original)
            changed['clusters'][ri]['candidates'][fi][field][ei].update(patch)
            reject(changed,reason)
        changed=deepcopy(original)
        changed['clusters'][3]['candidates'][1]['covered'].append({'code':'U+200D','gid':3,'via':'base-cmap'})
        reject(changed,'extraneous')
        changed=deepcopy(original)
        changed['clusters'][4]['layout_inputs']=[]
        reject(changed,'layout_inputs')
        changed=deepcopy(original)
        changed['clusters'][0]['candidates'][0]['covered']=[]
        reject(changed,'one ordered')
        changed=deepcopy(original)
        changed['clusters'][0]['candidates'][0]['covered'] *= 2
        reject(changed,'extraneous')
        changed=deepcopy(original)
        changed['clusters'][8]['candidates'][1]['covered'][0]['gid'] += 1
        reject(changed,'conflicting')
        report.write_text(json.dumps(original),encoding='utf8')
        assert cli('inspect',report,'--cluster',0).returncode == 0
        print('PASS 16 isolated evidence edits rejected before printing; intact report reopened')
        print('PASS ordinary glyph, gid zero/type, repeated scalars, UVS, standalone selector, ZWJ/layout, missing and duplicate witnesses')

if __name__=='__main__':
    main()
