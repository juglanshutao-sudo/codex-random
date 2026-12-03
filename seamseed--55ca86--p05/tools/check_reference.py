"""Compare independently published FDSN JSON fields with the binary scanner."""
from pathlib import Path
import hashlib
import json
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from seamseed import audit

binary, reference = map(Path, sys.argv[1:])
report = audit([binary])
assert not report['file_problems']
data = json.loads(reference.read_text())
assert len(data) == len(report['records'])
for expected, actual in zip(data, report['records']):
    assert not actual['issues']
    fields = dict(source='SID', length='RecordLength', start_utc='StartTime',
                  encoding='EncodingFormat', rate_or_period='SampleRate', samples='SampleCount',
                  publication_version='PublicationVersion', payload_bytes='DataLength',
                  extra_header_bytes='ExtraLength')
    for got, field in fields.items():
        assert actual[got] == expected[field], (got, expected[field], actual[got])
    assert actual['flags'] == expected['Flags']['RawUInt8']
    assert int(actual['crc_computed'], 16) == int(expected['CRC'], 16)
    assert actual['timing_quality'] == expected['ExtraHeaders']['FDSN']['Time']['Quality']
    print(actual['source'], actual['start_utc'], actual['samples'], actual['crc_computed'],
          '12 reference fields match')
print('binary sha256', hashlib.sha256(binary.read_bytes()).hexdigest())
print('json sha256', hashlib.sha256(reference.read_bytes()).hexdigest())
