"""Independent one-metre numerical experiment for the thermal-window criterion."""
from bisect import bisect_left
from fractions import Fraction
from pathlib import Path
import json

ROOT = Path(__file__).resolve().parent


def enumerate_window(points):
    heights, temperatures = zip(*points)
    def value(height):
        i = bisect_left(heights, height)
        if heights[i] == height:
            return Fraction(temperatures[i])
        weight = Fraction(height-heights[i-1], heights[i]-heights[i-1])
        return temperatures[i-1] + weight*(temperatures[i]-temperatures[i-1])
    base = heights[0]
    slopes = [(1000*(value(base)-value(h))/(h-base), h) for h in range(base+1, base+2001)]
    worst = max(slopes, key=lambda pair: pair[0])
    return {'endpoint': float(slopes[-1][0]), 'max': float(worst[0]),
            'first_max_m': worst[1], 'accept': worst[0] <= 2}


if __name__ == '__main__':
    rows = (ROOT/'samples/corpus-christi-20260101-00.txt').read_text().splitlines()
    print(json.dumps({'declared_levels':int(rows[0][32:36]),'read_levels':len(rows)-1,
                      'station_marks':[{'line':i,'height_m':int(row[16:21])}
                                       for i,row in enumerate(rows[1:],2) if row[1]=='2']}))
    for name, points in {
        'internal_dip': [(5000,0),(5200,0),(5550,-4),(6000,-1),(7000,-2)],
        'threshold': [(5000,0),(7000,-4)],
        'endpoint_over': [(5000,0),(6500,0),(7000,-5)]}.items():
        print(json.dumps({'fixture':name, **enumerate_window(points)}))
