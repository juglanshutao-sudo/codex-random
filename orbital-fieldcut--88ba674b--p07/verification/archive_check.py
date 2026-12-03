"""Verify declared entity properties and detect a changed archive or edited export."""
from pathlib import Path
import hashlib
import shutil
import subprocess
import sys
import tempfile
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
NS = '{http://pds.nasa.gov/pds4/pds/v1}'


def run(*args, ok=True):
    result = subprocess.run([sys.executable, '-B', str(ROOT/'fieldcut.py'), *map(str,args)],
                            capture_output=True, text=True)
    assert (result.returncode == 0) == ok, (result.stdout, result.stderr)
    return result


with tempfile.TemporaryDirectory() as d:
    here = Path(d)
    name = 'test_group_fields'
    data = here/(name+'.dat')
    shutil.copyfile(ROOT/'fixtures'/data.name, data)
    label = here/(name+'.xml')
    xml = ET.parse(ROOT/'fixtures'/label.name)
    file = xml.find('.//'+NS+'File')
    size = ET.SubElement(file, NS+'file_size', unit='byte')
    size.text = str(data.stat().st_size)
    ET.SubElement(file, NS+'md5_checksum').text = hashlib.md5(data.read_bytes(), usedforsecurity=False).hexdigest()
    xml.write(label, encoding='utf-8', xml_declaration=True)
    out = here/'result'
    cut = ('extract', label, '--table','#2','--field','g1/g1/f2','--records','21','--groups','10,5','--out')
    run(*cut, out)
    run('verify', label, out)
    csv = out/'values.csv'
    csv.write_bytes(csv.read_bytes()+b'changed')
    assert 'values.csv' in run('verify', label, out, ok=False).stderr
    original = data.read_bytes()
    data.write_bytes(bytes([original[0]^1])+original[1:])
    assert 'md5_checksum' in run(*cut, here/'other', ok=False).stderr
    data.write_bytes(original)
    size.text = str(len(original)+8)
    xml.write(label, encoding='utf-8', xml_declaration=True)
    assert 'file_size' in run(*cut, here/'other', ok=False).stderr
print('source replay, edited export, unselected-byte mutation and declared size checked')
