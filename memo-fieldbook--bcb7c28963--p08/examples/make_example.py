"""Generate a deterministic, invented field-site inventory for recovery exercises."""
import argparse
from pathlib import Path
import struct


def build():
    fields = [('SITE', 'C', 12, 0), ('DEPTH_CM', 'N', 6, 1),
              ('VISITED', 'D', 8, 0), ('WET', 'L', 1, 0), ('REMARKS', 'M', 10, 0)]
    notes = (b'Transect A: ' + b'clay lens; ' * 45).ljust(511, b'.')
    dbt_header = bytearray(512)
    struct.pack_into('<I', dbt_header, 0, 7)
    dbt_header[16] = 3
    dbt = bytes(dbt_header) + (notes + b'\x1a\x1a').ljust(1024, b'\x00')
    dbt += (b'Ridge: caf\x82 field log.\r\nLayer B.\x1a\x1a').ljust(512, b'\x00')
    dbt += (b'Uncertain note without end. ').ljust(512, b'.')
    dbt += (b'Confirmed separate site.\x1a\x1a').ljust(512, b'\x00')
    dbt += b'Old revision, no DBF reference.\x1a\x1a'.ljust(512, b'\x00')
    cases = [('A-17', b' ', b'1'), ('A-17-old', b'*', b'1'), ('Riv\xe8re', b' ', b'3'),
             ('Slope', b' ', b'4'), ('Lower', b' ', b'5'), ('Sand', b' ', b''),
             ('Bedrock', b' ', b'one'), ('Gully', b'*', b'99')]
    header = bytearray(32)
    header[:4] = bytes([0x83, 91, 6, 14])
    struct.pack_into('<IHH', header, 4, len(cases), 33 + len(fields)*32,
                     1 + sum(f[2] for f in fields))
    for name, kind, width, decimals in fields:
        descriptor = bytearray(32)
        descriptor[:len(name)] = name.encode('ascii')
        descriptor[11] = ord(kind)
        descriptor[16:18] = bytes([width, decimals])
        header += descriptor
    dbf = bytearray(header + b'\r')
    for name, flag, ptr in cases:
        dbf += flag + name.encode('cp850').ljust(12) + b'  42.5' + b'19910614Y' + ptr.rjust(10)
    return bytes(dbf + b'\x1a'), dbt


if __name__ == '__main__':
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument('new_directory', type=Path)
    dest = args.parse_args().new_directory
    dest.mkdir()
    for suffix, content in zip(('DBF', 'dbt'), build()):
        (dest / ('SITES.' + suffix)).write_bytes(content)
