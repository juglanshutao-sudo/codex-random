"""Construct the documented two-file commissioning example from analytic elevations."""
import csv
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def elevation(x):
    wave = 2.6 * math.sin(2*math.pi*x/6.1) + 0.9 * math.sin(2*math.pi*x/2.85)
    bump = 25 * math.exp(-((x-66.5)/0.75)**2)
    return round(wave+bump, 5), round(-wave+0.8*bump, 5)


def main():
    for filename, start, end in [('survey-a.csv', 0, 176), ('survey-b.csv', 176, 480)]:
        with (ROOT/'examples'/filename).open('w', newline='') as stream:
            writer = csv.writer(stream, lineterminator='\n')
            writer.writerow(['distance', 'left', 'right'])
            for i in range(start, end+1):
                x = i/4
                if 88 < x < 92:
                    continue
                left, right = elevation(x)
                writer.writerow([x, left, '' if 31 <= x <= 35 else right])


if __name__ == '__main__':
    main()
