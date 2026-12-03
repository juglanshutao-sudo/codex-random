"""Public-fixture oracle and executable CLI regressions. Python stdlib only."""
import csv
import hashlib
import json
from pathlib import Path
import shutil
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory
import xml.etree.ElementTree as ET

BASE = Path(__file__).resolve().parents[1]
LABEL = BASE / 'fixtures/test_group_fields.xml'
DATA = LABEL.with_suffix('.dat')
N = '{http://pds.nasa.gov/pds4/pds/v1}'


def cli(*args, error=None):
    result = subprocess.run([sys.executable, str(BASE/'fieldcut.py'), *map(str, args)],
                            text=True, capture_output=True)
    if error is None:
        assert result.returncode == 0, (args, result.stderr)
    else:
        assert result.returncode == 2 and error in result.stderr, (args, result.returncode, result.stderr)
        assert 'Traceback' not in result.stderr
    return result


def run(tmp):
    original = DATA.read_bytes()
    assert hashlib.sha256(original).hexdigest() == 'a5268f735c5e3ffd71d15e661e4d4004541d273328aa4806843d5dbf886c393e'
    assert hashlib.sha256(LABEL.read_bytes()).hexdigest() == '8d8bd140060db9022d90d07625f380af449f46806cd0825c3195ce9681343b37'
    catalog = json.loads(cli('inspect', LABEL, '--json').stdout)
    assert [(t['offset'], t['stop'], t['records']) for t in catalog] == [(0,16800,21), (16800,35280,21)]
    checked = 0
    # Independent fixed record oracle. Unpack WHOLE records in one operation,
    # then select matrix columns. It neither reads XML nor calls fieldcut code.
    for table, width, start, paths in [
        ('two_group_fields', 100, 0, ['g1/g1/f1', 'g1/g1/f2']),
        ('three_group_fields', 110, 16800, ['g1/f1', 'g1/g1/f1', 'g1/g1/f2']),
    ]:
        for p, path in enumerate(paths):
            output = tmp/f't{width}-{p}'
            args = ['extract', LABEL, '--table', table, '--records', '*', '--field', path, '--out', output]
            if width == 100:
                args.append('--allow-count-mismatch')
            cli(*args)
            report = json.loads((output/'evidence.json').read_text())
            with (output/'values.csv').open(newline='') as source:
                records = list(csv.DictReader(source))
            cursor = 0
            for row in range(21):
                rowstart = start + width*8*row
                values = struct.unpack_from(f'>{width}d', original, rowstart)
                for outer in range(10):
                    columns = range(1) if path == 'g1/f1' else range(5)
                    for inner in columns:
                        if width == 100:
                            column = outer*10 + inner*2 + p
                        else:
                            column = outer*11 + (0 if p == 0 else inner*2 + p)
                        pos = rowstart + column*8
                        idx = [outer+1] if path == 'g1/f1' else [outer+1, inner+1]
                        assert report['samples'][cursor] == dict(record=row+1, groups=idx, start=pos, stop=pos+8,
                                                                 hex=original[pos:pos+8].hex(), value=values[column])
                        record = records[cursor]
                        assert [int(record[g['path']]) for g in report['metadata']['field']['groups']] == idx
                        assert (record['table'], record['field'], int(record['record']), int(record['start']),
                                int(record['stop']), float(record['value'])) == (table,path,row+1,pos,pos+8,values[column])
                        cursor += 1
            assert len(records) == report['metadata']['sample_count'] == len(report['samples']) == cursor
            assert bool(report['metadata']['table']['warnings']) == (width == 100)
            checked += cursor
    print(f'public fixture: {checked} addressed doubles, raw spans, CSV and JSON agree with full-record struct oracle')
    assert checked == 4410

    def cut(label=LABEL, table='#2', field='g1/g1/f2', rec='1', groups=None, extra=(), error=None):
        dest = tmp/'cut'
        args = ['extract', label, '--table', table, '--field', field, '--records', rec, '--out', dest, *extra]
        if groups is not None:
            args += ['--groups', groups]
        cli(*args, error=error)
        if error:
            assert not dest.exists()
            return
        return dest

    for options, error in [
        ({'table':'#1'}, 'declares groups=12'), ({'field':'PIXEL_CORNER_LON'}, '3 matches'),
        ({'table':'unknown'}, '0 matches'), ({'field':'unknown'}, '0 matches'),
        ({'rec':'2:1'}, 'ordered inclusive'), ({'rec':'1:22'}, 'ordered inclusive'),
        ({'rec':'0'}, 'expected N'), ({'groups':'11,1'}, 'ordered inclusive'),
        ({'groups':'1'}, 'expected 2 group'), ({'groups':'1,5:4'}, 'ordered inclusive'),
    ]:
        cut(**options, error=error)
    dest = cut(rec='20:21', groups='10,4:5')
    sample = BASE/'sample/last-corners'
    assert all((dest/f).read_bytes() == (sample/f).read_bytes() for f in ('evidence.json','values.csv'))
    cli('extract', LABEL, '--table','#2','--field','g1/f1','--records','*','--out',dest,error='already exists')
    assert (dest/'evidence.json').read_bytes() == (sample/'evidence.json').read_bytes()
    shutil.rmtree(dest)
    print('range order, bounds, duplicate names, missing table/path, count override, output preservation and sample replay verified')

    local_label = tmp/'case.xml'
    local_data = tmp/DATA.name
    shutil.copyfile(LABEL, local_label)
    cut(local_label, error='missing adjacent')
    local_data.write_bytes(original[:-1])
    cut(local_label, error='truncated table')
    local_data.write_bytes(original)
    for tag, replacement, diagnostic in [
        ('group_length', '879', 'not divisible'), ('group_location', '2', 'exceeds parent size'),
        ('field_location', '83', 'exceeds parent size'), ('field_length','4','requires 8 bytes'),
        ('data_type', 'ASCII_String', 'unsupported data_type'), ('record_length','0','integer >= 1')
    ]:
        tree = ET.parse(LABEL)
        target = tree.findall('.//'+N+'Table_Binary')[1]
        target.find('.//'+N+tag).text = replacement
        tree.write(local_label)
        cut(local_label, error=diagnostic)
    tree = ET.parse(LABEL)
    leaves = tree.findall('.//'+N+'Table_Binary')[1].findall('.//'+N+'Field_Binary')
    leaves[-1].find(N+'field_location').text = '2'
    tree.write(local_label)
    cut(local_label, error='overlapping declarations')
    leaves[-1].find(N+'field_location').text = '9'
    ET.SubElement(leaves[-1], N+'Packed_Data_Fields')
    tree.write(local_label)
    cut(local_label, error='bit fields')
    local_label.write_text('<broken')
    cut(local_label, error='unclosed')
    print('missing and truncated entity, malformed XML, overlap, stride, field bounds/type/length and packed-bit rejection verified')

    # One packed-by-test-author table covers every advertised scalar encoding.
    types = [('UnsignedByte','>B',250),('SignedByte','>b',-120)]
    for endian, prefix in [('MSB','>'),('LSB','<')]:
        for n, c in [(2,'h'),(4,'i'),(8,'q')]:
            types += [(f'Signed{endian}{n}',prefix+c,-32017), (f'Unsigned{endian}{n}',prefix+c.upper(),2**(n*8)-7)]
        types += [(f'IEEE754{endian}Single',prefix+'f',13.25),(f'IEEE754{endian}Double',prefix+'d',-99.125)]
    fields, body = [], bytearray()
    for dtype, fmt, val in types:
        encoded = struct.pack(fmt,val)
        fields.append(f'<Field_Binary><name>{dtype}</name><field_location>{len(body)+1}</field_location>'
                      f'<data_type>{dtype}</data_type><field_length>{len(encoded)}</field_length>'
                      f'<scaling_factor>0.5</scaling_factor><value_offset>7</value_offset>'
                      f'<Special_Constants><missing_constant>{val}</missing_constant></Special_Constants></Field_Binary>')
        body.extend(encoded)
    local_data.write_bytes(b'PAD'+body)
    local_label.write_text(f'<P xmlns="{N[1:-1]}"><File_Area_Observational><File><file_name>{local_data.name}'
                          f'</file_name></File><Table_Binary><offset>3</offset><records>1</records><Record_Binary>'
                          f'<fields>{len(fields)}</fields><groups>0</groups><record_length>{len(body)}</record_length>'
                          + ''.join(fields) + '</Record_Binary></Table_Binary></File_Area_Observational></P>')
    for dtype, fmt, val in types:
        out = cut(local_label, '#1', dtype)
        report = json.loads((out/'evidence.json').read_text())
        assert report['samples'][0]['value'] == val and report['samples'][0]['hex'] == struct.pack(fmt,val).hex()
        assert report['metadata']['field']['special_constants']['missing_constant'] == str(val)
        shutil.rmtree(out)
    print(f'{len(types)} scalar encodings checked with little/big endian and raw scaling/special constants metadata')


if __name__ == '__main__':
    with TemporaryDirectory() as folder:
        run(Path(folder))
