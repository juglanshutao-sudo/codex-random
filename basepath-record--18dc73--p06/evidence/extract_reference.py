"""Extract the official expected states for DET198404100 from a local 1984csvs.zip."""
import csv
import io
import sys
from zipfile import ZipFile

fields = ('gid event inning vis_home batter outs_pre outs_post '
          'br1_pre br2_pre br3_pre br1_post br2_post br3_post '
          'run_b run1 run2 run3 runs').split()
writer = csv.DictWriter(sys.stdout, fields, extrasaction='ignore', lineterminator='\n')
writer.writeheader()
with ZipFile(sys.argv[1]) as archive:
    with archive.open('1984plays.csv') as source:
        for row in csv.DictReader(io.TextIOWrapper(source, encoding='latin1')):
            if row['gid'] == 'DET198404100':
                writer.writerow(row)
