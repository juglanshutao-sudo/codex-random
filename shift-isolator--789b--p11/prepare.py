"""Convert the original UCI hydraulic archive to a cycle-level CSV, retaining stable cycles."""
import argparse
import csv
import hashlib
import io
import math
from pathlib import Path
import zipfile

from isolator import atomic, separate_files

ARCHIVE = '24128aad2ee45eea7e6b63ebbd9992cdf25d0483a2cebefbfc13bc69079af1f2'
FEATURES = ['flow_mean', 'flow_span', 'pressure_mean', 'pressure_switch', 'motor_w', 'oil_c', 'vibration']
META = ['cycle', 'label', 'cooler', 'valve', 'leakage', 'accumulator']
SENSORS = {'FS1': 600, 'PS2': 6000, 'EPS1': 6000, 'TS1': 60, 'VS1': 60}


def derive(archive, out):
    separate_files(out, archive)
    if hashlib.sha256(Path(archive).read_bytes()).hexdigest() != ARCHIVE:
        raise ValueError('archive differs from UCI reference')
    with zipfile.ZipFile(archive) as z:
        profiles = [list(map(int, line.split())) for line in z.read('profile.txt').splitlines()]
        fields = {}
        for name, size in SENSORS.items():
            records = []
            with z.open(name + '.txt') as file:
                for line in file:
                    v = list(map(float, line.split()))
                    if len(v) != size or not all(map(math.isfinite, v)):
                        raise ValueError('bad sensor samples: ' + name)
                    mean = math.fsum(v) / size
                    if name == 'FS1':
                        records.append((mean, max(v) - min(v)))
                    elif name == 'PS2':
                        records.append((mean, math.fsum(v[:100]) / 100 - mean))
                    else:
                        records.append((mean,))
            if len(records) != len(profiles):
                raise ValueError('incomplete sensor: ' + name)
            fields[name] = records
    file = io.StringIO(newline='')
    writer = csv.writer(file, lineterminator='\n')
    writer.writerow(META + FEATURES)
    for i, (cooler, valve, leakage, acc, unstable) in enumerate(profiles):
        if unstable == 0:
            values = [f'{value:.8f}' for channel in SENSORS for value in fields[channel][i]]
            writer.writerow([i + 1, int(leakage > 0), cooler, valve, leakage, acc, *values])
    atomic(out, file.getvalue().encode('utf-8'))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive')
    parser.add_argument('out')
    args = parser.parse_args()
    derive(args.archive, args.out)
