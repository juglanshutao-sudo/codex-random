"""Read both positional V1 and namespaced frame tables without losing legal labels."""
import csv
import json
from pathlib import Path
import numpy as np

FIELDS = ['center_seconds', 'stft_energy', 'ambiguous_fraction']


def columns(names, version=3):
    metrics = ['fit_residual_fraction'] if version == 3 else []
    return [*FIELDS, *metrics, *('source:' + n for n in names)]


def read_export(folder):
    report = json.loads((folder/'report.json').read_text())
    names = report['names']
    version = report.get('frame_table_version',1)
    expected = [*FIELDS,*names] if version == 1 else columns(names,version)
    if version not in (1,2,3):
        raise ValueError('unknown frame table version')
    with (folder/'frames.csv').open(newline='') as f:
        rows = csv.reader(f)
        if next(rows,None) != expected:
            raise ValueError('frame columns disagree with report and format version')
        # V1 can have duplicate headers. Source order was recorded in the report.
        values = np.asarray(list(rows),dtype=float)
    if values.shape != (report['frames'],len(expected)) or not np.isfinite(values).all():
        raise ValueError('invalid frame table dimensions or values')
    return report, values


def canonical_copy(folder,destination):
    report, data = read_export(folder)
    with destination.open('x',newline='') as f:
        writer = csv.writer(f)
        writer.writerow(columns(report['names'],report.get('frame_table_version',1)))
        writer.writerows(data)
    return {'input_version':report.get('frame_table_version',1),'frames':len(data),'output':str(destination)}
