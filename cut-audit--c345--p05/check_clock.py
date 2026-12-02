"""V0: count physical frames by visiting every printable label."""
from timecode_math import frame_number

def verify_clock():
    counts = {}
    for base in (30, 60):
        drop = 2 if base == 30 else 4
        next_frame = 0
        rejected = 0
        for minute in range(11):
            for second in range(60):
                for label in range(base):
                    tc = f'00:{minute:02}:{second:02};{label:02}'
                    if minute % 10 and second == 0 and label < drop:
                        try:
                            frame_number(tc, base, True)
                        except ValueError:
                            rejected += 1
                            continue
                        raise AssertionError(f'invalid label accepted: {tc}')
                    assert frame_number(tc, base, True) == next_frame, tc
                    next_frame += 1
        assert frame_number('00:10:00;00', base, True) == 17982 * (base // 30)
        assert frame_number('01:00:00;00', base, True) == 107892 * (base // 30)
        counts[base] = (next_frame, rejected)
    return counts

if __name__ == '__main__':
    print(verify_clock())
