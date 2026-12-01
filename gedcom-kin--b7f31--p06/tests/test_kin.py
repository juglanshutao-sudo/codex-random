from pathlib import Path
import subprocess
import sys
import unittest

from kin import InputError, audit

ROOT = Path(__file__).resolve().parents[1]


def ged(body, ver='7.0'):
    return f'0 HEAD\n1 GEDC\n2 VERS {ver}\n{body}\n0 TRLR\n'.encode()


class AuditTests(unittest.TestCase):
    def test_mill(self):
        report = audit((ROOT/'examples/mill.ged').read_bytes())
        findings = {f['code']: f for f in report['findings']}
        self.assertEqual(set(findings), {'ANCESTRY_CYCLE','DANGLING','ONE_SIDED'})
        self.assertEqual(findings['ANCESTRY_CYCLE']['lines'], [7,8,12,13,19,20,23,24])
        self.assertEqual(findings['ONE_SIDED']['lines'], [16,18])
        self.assertEqual(findings['DANGLING']['lines'], [17])
        self.assertEqual(report['summary']['void_placeholders'], 1)
        self.assertEqual(audit((ROOT/'examples/mill-reconciled.ged').read_bytes())['findings'], [])

    def test_duplicates_wrong_type_dangling_bad_pointer(self):
        r = audit(ged('0 @A@ INDI\n1 FAMS @S@\n1 FAMC @D@\n1 FAMC @M@\n1 FAMS nope\n0 @D@ FAM\n0 @D@ FAM\n0 @S@ SOUR'))
        actual = {f['code']: f['lines'] for f in r['findings']}
        self.assertEqual(actual, dict(WRONG_TYPE=[5,11], AMBIGUOUS=[6,9,10], DANGLING=[7], BAD_POINTER=[8], DUPLICATE_ID=[9,10]))
        self.assertFalse(r['memberships'])

    def test_multipedigree_and_event_pointer(self):
        r = audit(ged('0 @X@ INDI\n1 ADOP\n2 FAMC @OTHER@\n1 FAMC @F@\n2 PEDI ADOPTED\n1 FAMC @F@\n2 PEDI FOSTER\n0 @F@ FAM\n1 CHIL @X@'))
        self.assertEqual(r['findings'], [])
        claims = r['memberships'][0]['claims']
        self.assertEqual([c['line'] for c in claims], [7,9,12])
        self.assertEqual(claims[1]['qualifiers'][0]['value'], 'FOSTER')

    def test_invalid_file_and_encoding(self):
        for data in (b'', b'0 TRLR',ged('0 @X@ INDI\n3 TAG'), b'0 HEAD\xff',ged('0 @X@ INDI','3.0')):
            with self.subTest(data=data), self.assertRaises(InputError):
                audit(data)
        utf16 = ged('0 @X@ INDI\n1 FAMS @VOID@\n0 @VOID@ FAM\n1 HUSB @X@','5.5.1').decode().encode('utf-16')
        self.assertFalse(audit(utf16)['findings'])

    def test_disjoint_components_and_diamond(self):
        body = '0 @I1@ INDI\n1 FAMS @F1@\n1 FAMC @F1@\n0 @F1@ FAM\n1 CHIL @I1@\n1 WIFE @I1@'
        r = audit(ged(body+'\n'+body.replace('1@','2@')))
        self.assertEqual([f['code'] for f in r['findings']], ['ANCESTRY_CYCLE']*2)
        edges = [(0,1),(0,2),(1,3),(2,3)]
        people = ['0 @P%d@ INDI' % i for i in range(4)]
        families = []
        for i,(a,b) in enumerate(edges):
            people[a] += f'\n1 FAMS @F{i}@'
            people[b] += f'\n1 FAMC @F{i}@'
            families.append(f'0 @F{i}@ FAM\n1 HUSB @P{a}@\n1 CHIL @P{b}@')
        self.assertEqual(audit(ged('\n'.join(people+families)))['findings'], [])

    def test_deep_graph(self):
        count = 2100
        files = [f'0 @I{i}@ INDI\n1 FAMS @F{i}@\n0 @F{i}@ FAM\n1 HUSB @I{i}@' for i in range(count)]
        for i in range(count-1):
            files[i] += f'\n1 CHIL @I{i+1}@'
            files[i+1] = files[i+1].replace(' INDI\n',f' INDI\n1 FAMC @F{i}@\n')
        self.assertFalse(audit(ged('\n'.join(files)))['findings'])

    def test_cli_roundtrip(self):
        import json
        def cli(*args, data=b''):
            return subprocess.run([sys.executable,str(ROOT/'kin.py'), *args],input=data,capture_output=True)
        raw = (ROOT/'examples/mill.ged').read_bytes()
        result = cli('-', '--json',data=raw)
        self.assertEqual(result.returncode,1)
        self.assertEqual(json.loads(result.stdout)['summary']['findings'],3)
        result = cli('-', '--show','@IREN@', '--json',data=raw)
        self.assertEqual(result.returncode,0)
        self.assertEqual(len(json.loads(result.stdout)['memberships']),2)
        self.assertEqual(cli('-', '--show','@absent@',data=raw).returncode,2)
        self.assertEqual(cli('-',data=b'bad').returncode,2)


if __name__ == '__main__':
    unittest.main()
