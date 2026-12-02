import csv
from decimal import Decimal
import hashlib
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from decade_strip import Invalid, compare, decode, encode, editable, FIELDS

SAMPLES = ROOT / 'samples'


def record(year, *values, core='A'):
    return f'{core:<8}{year:4}' + ''.join(' ' * 6 if x is None else f'{x:6}' for x in values) + '\n'


class Records(unittest.TestCase):
    def test_harvard_archive_matches_separately_released_years(self):
        raw = (SAMPLES / 'TP_BELE.rwl').read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(), '6b153f7c609fc37e40fcedcefddd068262654103075e8828d9386deeb5e85973')
        meta, rows = decode(raw)
        with (SAMPLES / 'hf407-03-bele.csv').open() as f:
            expected = {(r['core'], int(r['year'])): Decimal(r['rw']) for r in csv.DictReader(f)}
        got = {(r['series'], r['year']): Decimal(r['width_mm']) for r in rows}
        self.assertEqual((len(rows), len(got)), (164, 164))
        self.assertEqual(got, expected)
        self.assertEqual(meta['series']['TP2058w']['stop_line'], 18)

    def test_physical_locations_gaps_missing_and_mixed_precision(self):
        meta, rows = decode((SAMPLES / 'edge-synthetic.rwl').read_bytes())
        c = {r['year']: r for r in rows if r['series'] == 'C01'}
        self.assertEqual([(y,c[y]['status'],c[y]['width_mm'],c[y]['source_token']) for y in c],
                         [(1997,'observed','0.17',17), (1998,'observed','0.00',0),
                          (1999,'missing','',-999), (2000,'missing','','(gap)'), (2001,'missing','','(gap)'),
                          (2002,'missing','','(blank)'), (2003,'observed','0.25',25)])
        self.assertEqual((c[2002]['source_line'], c[2002]['source_column']), (2,13))
        self.assertEqual((rows[7]['width_mm'], meta['series']['F02']['step_mm']), ('0.999','0.001'))

    def test_unambiguous_hyphen_in_identifier(self):
        raw = record(980,120,999,core='FOREST1-').encode()
        meta, rows = decode(raw)
        self.assertEqual([(r['series'],r['year']) for r in rows],[('FOREST1-',980)])
        compare(meta,{'FOREST1-':[(980,120)]},encode(meta,{'FOREST1-':[(980,120)]}))

    def test_explicit_column_eight_and_bce_boundary(self):
        raw=record(1980,7,999,core='FOREST1-').encode()
        meta,rows=decode(raw,year_layout='four')
        self.assertEqual(rows[0]['series'],'FOREST1-')
        self.assertEqual(rows[0]['year'],1980)
        compare(meta,{'FOREST1-':[(1980,7)]},raw)
        data={'A':[(y,3) for y in range(-1002,-983)]}
        meta={'headers':[],'series':{'A':{'stop':999,'step_mm':'0.01'}},'year_layout':'bce'}
        compare(meta,data,encode(meta,data))

    def test_bad_sources(self):
        for raw, reason in [
            (record(1950,10,999,25,999), 'column 19: interior 999'),
            (record(1950,10,-9999,22,-9999), 'interior -9999'),
            (record(1959,12,13,999), 'decade boundary'),
            (record(1958,2,3)+record(1959,5,999),'overlaps'),
            (record(1955,27),'unit is unknown'),
            (record(1950,999), 'stop without observations'),
            (record(1950,10,999)+record(1960,2,-9999,core='B')+record(1970,4,999), 'reappears'),
            ('ABCDEFG-1200     5   999\n', 'column 8'),
            ('A       1990     x   999\n', 'column 13'),
            ('A       1990     5\t 999\n', 'tabs'),
            ('','no series')
        ]:
            with self.subTest(raw=raw), self.assertRaisesRegex(Invalid,reason):
                decode(raw.encode())

    def test_decade_boundary_and_four_column_year_edges(self):
        for first in [-999,-12,-4,0,1997,9990,9999]:
            years = range(first,min(first + 12,10000))
            meta = {'headers':[],'series':{'A':{'stop':999,'step_mm':'0.01'}}}
            expected = {'A':[(y,y % 31) for y in years]}
            raw = encode(meta,expected)
            compare(meta,expected,raw)
            if years[-1] == 9999:
                self.assertTrue(raw.rstrip().endswith(b'   999'))

    def test_separate_stop_and_eleven_fields(self):
        for stop in [-9999,999]:
            for ending in [record(1990,*range(10),stop),record(1990,*range(10))+record(2000,stop)]:
                _, rows = decode(ending.encode())
                self.assertEqual([r['year'] for r in rows], list(range(1990,2000)))

    def test_reject_unrepresentable_edits(self):
        meta, _ = decode(record(1990,1,999).encode())
        def row(year, width):
            return dict(zip(FIELDS,('A',year,'observed',width,'0.01','','','')))
        for rows, error in [([row('1990','9.99')],'stop marker'),([row('1990','0.101')],'cannot be represented'),
                            ([row('1990','10000.00')],'six columns'),([row('1990','1'),row('1990','2')],'expected year'),
                            ([row('1990','1'),row('1992','2')],'missing rows'),([row('-1000','2')],'four-column')]:
            with self.subTest(rows=rows), self.assertRaisesRegex(Invalid,error):
                editable(rows,meta['series'])


class CLI(unittest.TestCase):
    def test_edit_publish_reopen_and_recovery(self):
        with tempfile.TemporaryDirectory() as folder:
            work = Path(folder)
            def cli(*args, status=0):
                run = subprocess.run([sys.executable,str(ROOT/'decade_strip.py'),*map(str,args)],
                                     capture_output=True,text=True)
                self.assertEqual(run.returncode,status,run.stderr)
                return run.stdout if status == 0 else run.stderr
            source = work/'input.rwl'
            header = b'STATION METADATA \xe8\r\n'
            source.write_bytes(header + (SAMPLES/'edge-synthetic.rwl').read_bytes())
            bundle, out = work/'edit', work/'released.rwl'
            cli('unpack',source,bundle,'--header-lines','1')
            self.assertEqual((bundle/'source.rwl').read_bytes(),source.read_bytes())
            self.assertIn('output exists',cli('unpack',source,bundle,'--header-lines','1',status=2))
            annual = bundle/'observations.csv'
            text = annual.read_text()
            for field, new_value in [('source_line','7777'), ('source_column','555'), ('source_token','123456')]:
                with annual.open() as f: changed=list(csv.DictReader(f))
                changed[0][field]=new_value
                with annual.open('w',newline='') as f:
                    writer=csv.DictWriter(f,FIELDS); writer.writeheader(); writer.writerows(changed)
                message=cli('verify',bundle,source,status=2)
                self.assertIn('CSV row 2',message)
                self.assertIn(field,message)
                annual.write_text(text)
            extra='C01,1996,observed,0.10,0.01,,,(new)\n'
            annual.write_text(text+extra)
            cli('pack',bundle,work/'extended.rwl')
            annual.write_text(text+extra.replace('(new)','10'))
            self.assertIn('source_token',cli('pack',bundle,work/'unverified.rwl',status=2))
            annual.write_text(text.replace('observed,0.17','observed,9.99'))
            self.assertIn('CSV row 2',cli('pack',bundle,out,status=2))
            self.assertFalse(out.exists())
            annual.write_text(text.replace('observed,0.17','observed,0.24'))
            cli('pack',bundle,out)
            cli('verify',bundle,out)
            self.assertIn('C01 1997',cli('verify',bundle,source,status=2))
            self.assertTrue(out.read_bytes().startswith(header.replace(b'\r\n',b'\n')))
            self.assertIn('File exists',cli('pack',bundle,out,status=2))
            again=work/'reopened'
            cli('unpack',out,again,'--header-lines',1)
            with (again/'observations.csv').open() as f:
                rows = list(csv.DictReader(f))
            self.assertEqual((rows[0]['width_mm'],rows[0]['source_token']), ('0.24','24'))
            self.assertEqual(sum(r['status']=='missing' for r in rows),5)
            (bundle/'source.rwl').write_bytes(out.read_bytes())
            self.assertIn('SHA-256',cli('pack',bundle,work/'next.rwl',status=2))


if __name__ == '__main__':
    unittest.main()
