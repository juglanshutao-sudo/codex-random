"""Extract only event facts, independently from each of OMEGA's two PDFs."""
import csv
import re
import subprocess
import sys
from pathlib import Path


def pdf_lines(path, pages):
    cmd = ['pdftotext', '-layout', *pages, str(path), '-']
    return subprocess.check_output(cmd, text=True).splitlines()


def write(path, header, rows):
    with path.open('w', newline='', encoding='utf-8') as out:
        writer = csv.writer(out, lineterminator='\n')
        writer.writerow(header)
        writer.writerows(rows)


def extract(folder, out):
    entries, positions = [], []
    for line in pdf_lines(folder / 'entries.pdf', ['-f', '66', '-l', '67']):
        cols = re.split(r'\s{2,}', line.strip())
        if len(cols) >= 3 and re.fullmatch(r'[A-Z]{3}', cols[1]) and re.fullmatch(r'\d{1,2} [A-Z]{3} \d{4}', cols[2]):
            name, nat = cols[:2]
            time = cols[-1] if re.fullmatch(r'(?:\d+:)?\d+\.\d{2}', cols[-1]) else 'NT'
            entries.append([f'S{len(entries)+1:03}', name, nat, time])
    heat = None
    for line in pdf_lines(folder / 'start.pdf', []):
        group = re.match(r'Heat (\d+) of 9', line.strip())
        if group:
            heat = int(group[1])
        cols = re.split(r'\s{2,}', line.strip())
        if len(cols) >= 4 and cols[0].isdigit() and re.fullmatch(r'[A-Z]{3}', cols[2]):
            positions.append([heat, int(cols[0]), cols[1], cols[2], cols[-1] if len(cols)>4 else 'NT'])
    assert len(entries) == len(positions) == 84, (len(entries), len(positions))
    write(out/'singapore.csv', ['id','name','club','time'], entries)
    write(out/'official.csv', ['heat','lane','name','club','time'], positions)


if __name__ == '__main__':
    extract(Path(sys.argv[1]), Path(sys.argv[2]))
