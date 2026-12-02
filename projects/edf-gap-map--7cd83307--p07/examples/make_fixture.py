"""Create a public-domain, artificial EDF+ with two rates and two annotation tracks."""
from pathlib import Path


def field(value, width):
    raw = str(value).encode('ascii')
    assert len(raw) <= width
    return raw.ljust(width, b' ')


def fixture(onsets=('+0.125', '+1.125', '+5.125'), mode='EDF+D',
            declared=None, duration='1', samples=(4, 32, 3, 24), event=True):
    labels = ['Test A', 'EDF Annotations', 'Test B', 'EDF Annotations']
    count = len(labels)
    fixed = [('0', 8), ('X X X X', 80), ('Startdate 01-JAN-2000 X X X', 80),
             ('01.01.00', 8), ('23.59.58', 8), (256 * (1 + count), 8),
             (mode, 44), (len(onsets) if declared is None else declared, 8),
             (duration, 8), (count, 4)]
    columns = [(labels, 16), ([''] * count, 80), (['uV', '', 'uV', ''], 8),
               ([-1] * count, 8), ([1] * count, 8), ([-32768] * count, 8),
               ([32767] * count, 8), ([''] * count, 80), (samples, 8), ([''] * count, 32)]
    data = bytearray(b''.join(field(v, w) for v, w in fixed))
    for values, width in columns:
        for value in values:
            data.extend(field(value, width))
    for rec, onset in enumerate(onsets):
        primary = onset.encode('ascii') + b'\x14\x14\0'
        secondary = b''
        if event and rec == 2:
            secondary = '+5.625\x150.25\x14Marker α\x14\0'.encode('utf-8')
        for channel, size in enumerate(samples):
            if channel == 1 or channel == 3:
                payload = primary if channel == 1 else secondary
                assert len(payload) <= 2 * size
                data.extend(payload.ljust(2 * size, b'\0'))
            else:
                for i in range(size):
                    data.extend((rec * 30 + i).to_bytes(2, 'little', signed=True))
    return bytes(data)


if __name__ == '__main__':
    Path(__file__).with_name('three-records.edf').write_bytes(fixture())
