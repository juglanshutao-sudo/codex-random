"""A one-dimensional height-field prototype with an independent expected profile."""
import json


def envelope(bed, rate):
    sign = 1 if rate > 0 else -1
    shadow = []
    for target in range(len(bed)):
        upstream = range(target - sign, -1 if sign == 1 else len(bed), -sign)
        shadow.append(max([0] + [
            bed[source] - abs(source-target)/abs(rate)
            for source in upstream
        ]) if rate else 0)
    return shadow


if __name__ == '__main__':
    single = [0,0,0,0,4,0,0,0,0]
    right = envelope(single,1)
    assert right == [0,0,0,0,0,3,2,1,0]
    assert envelope(single,-1) == right[::-1]
    assert envelope([0]*9,1) == [0]*9
    pair = envelope([4,0,2,0,0,0],1)
    assert pair == [0,3,2,1,0,0]
    assert envelope([0,0,4],1) == [0,0,0]
    print(json.dumps(dict(single=single,right=right,left=right[::-1],pair=pair,passed=5)))
