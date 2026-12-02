"""Measure information lost in a normal parse/write cycle."""
import csv
import hashlib
import io

raw = b'\xef\xbb\xbfID,v\r\n"001",1.00\r\n002,"line\r\nbreak"'
text = raw.decode('utf-8-sig')
stream = io.StringIO(text, newline='')
reader = csv.reader(stream)
out = io.StringIO(newline='')
writer = csv.writer(out)
pieces = []
for number, fields in enumerate(reader, 1):
    writer.writerow(fields)
    print(f'record {number} last physical line {reader.line_num}: {fields}')
    # Layout for this fixed probe: record 2 has a quoted ID, record 3
    # has a quoted value and no final line terminator.
    rendered = [f'"{s}"' if (number, i) in {(2, 0), (3, 1)} else s
                for i, s in enumerate(fields)]
    pieces.append(','.join(rendered) + ('\r\n' if number < 3 else ''))
for label, data in [('original', raw), ('CSV writer',out.getvalue().encode('utf-8-sig')),
                    ('with layout', ''.join(pieces).encode('utf-8-sig'))]:
    print(label, len(data), hashlib.sha256(data).hexdigest())
assert raw == ''.join(pieces).encode('utf-8-sig')
assert raw != out.getvalue().encode('utf-8-sig')
