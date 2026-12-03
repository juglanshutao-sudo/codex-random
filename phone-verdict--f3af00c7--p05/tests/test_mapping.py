import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from test_domains import ROOT, compare
from test_verdict import rows, tier
from grid_io import Grid, read_grid, write_grid


def write_tier(path,t):
    write_grid(Grid(t.start,t.end,(t,)),path)


def read_summary(out):
    return json.loads((out/'summary.json').read_text())


class Mapping(unittest.TestCase):
    def test_reviewer_case_strict_mapped_and_provenance(self):
        original=ROOT/'examples/candidate.TextGrid'
        raw=original.read_bytes().replace('"ɪ"'.encode(),b'"IH"')
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp)
            changed=d/'candidate.TextGrid'
            changed.write_bytes(raw)
            strict,mapped=d/'strict',d/'mapped'
            self.assertEqual(compare(original,changed,strict).returncode,0)
            rules=ROOT/'examples/ipa-arpa.json'
            self.assertEqual(compare(original,changed,mapped,'--label-map',rules).returncode,0)
            a,b=map(read_summary,(strict,mapped))
            self.assertEqual((a['measured'],a['edit_distance'],a['label_mapping']['mode']),(3,1,'literal'))
            self.assertEqual((b['measured'],b['edit_distance'],b['over_threshold']),(5,0,0))
            self.assertEqual(read_grid(mapped/'review.TextGrid').tiers[1].items[2].label,'IH')
            self.assertEqual(changed.read_bytes(),raw)
            info=b['label_mapping']
            self.assertEqual(info['sha256'],hashlib.sha256(rules.read_bytes()).hexdigest())
            self.assertEqual((mapped/info['copy']).read_bytes(),rules.read_bytes())
            self.assertEqual(info['rules'],[dict(side='candidate',source='IH',target='ɪ',intervals=1)])
            pair=rows(mapped/'pairs.tsv')[2]
            self.assertEqual([pair[k] for k in ('ref_label','cand_label','ref_comparison_label',
                                                'cand_comparison_label','relation')],['ɪ','IH','ɪ','ɪ','equivalent'])

    def test_sides_single_lookup_and_empty_label(self):
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp)
            r,c=d/'r',d/'c'
            write_tier(r,tier(['Y','X',''],[0,1,2,3]))
            write_tier(c,tier(['X','X','sil'],[0,1,2,3]))
            rules=d/'map.json'
            rules.write_text(json.dumps({'reference':{'X':'Z'},'candidate':{'X':'Y','Y':'Z','sil':''}}))
            out=d/'out'
            self.assertEqual(compare(r,c,out,'--label-map',rules).returncode,0)
            pair=rows(out/'pairs.tsv')
            self.assertEqual([x['relation'] for x in pair],['equivalent','different','equivalent'])
            self.assertEqual([x['cand_comparison_label'] for x in pair],['Y','Y',''])
            stats=read_summary(out)['label_mapping']['rules']
            self.assertIn(dict(side='candidate',source='Y',target='Z',intervals=0),stats)

    def test_mapping_creates_real_ambiguity(self):
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp)
            r,c,m=d/'r',d/'c',d/'m'
            write_tier(r,tier('xAB',[0,2,3,4]))
            write_tier(c,tier('xB',[0,2,4]))
            m.write_text('{"reference":{"A":"B"}}')
            for out,args in [(d/'strict',[]),(d/'mapped',['--label-map',m])]:
                self.assertEqual(compare(r,c,out,*args).returncode,0)
            self.assertFalse(read_summary(d/'strict')['multiple_optimal_paths'])
            s=read_summary(d/'mapped')
            self.assertTrue(s['multiple_optimal_paths'])
            self.assertEqual(s['measured'],0)
            self.assertIn('ambiguous_partner',{x['status'] for x in rows(d/'mapped'/'boundaries.tsv')})
            self.assertEqual(rows(d/'mapped'/'pairs.tsv')[-1]['cand_possible_ref'],'2,3')
            self.assertIn('ambiguous',{x['kind'] for x in rows(d/'mapped'/'queue.tsv')})

    def test_invalid_configuration_and_retry(self):
        r=ROOT/'examples/reference.TextGrid'
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp)
            m,out=d/'bad.json',d/'out'
            for data in [b'{}',b'[]',b'{"candidate":[]}',b'{"both":{"x":"a"}}',
                         b'{"candidate":{"a":"b","a":"b"}}',b'{"reference":{"x":1}}',
                         b'{"candidate":{"x":"z"},"candidate":{"z":"x"}}',b'not-json',b'\xff']:
                with self.subTest(data=data):
                    m.write_bytes(data)
                    p=compare(r,r,out,'--label-map',m)
                    self.assertEqual(p.returncode,2)
                    self.assertIn('bad.json',p.stderr)
                    self.assertFalse(out.exists())
            m.write_text('{"candidate":{"A":"a"}}')
            self.assertEqual(compare(r,r,out,'--label-map',m).returncode,0)
            self.assertEqual(read_summary(out)['label_mapping']['rules'][0]['intervals'],0)
