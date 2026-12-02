"""Count source fields and retain a small, directly checkable arithmetic probe."""
import hashlib
import json
from collections import Counter
from pathlib import Path
from statistics import median

source = Path('data/ca533.rwl').read_bytes()
lines = source.decode('ascii').splitlines()
counts = Counter(
    line[column:column + 6].strip()
    for line in lines for column in range(12, 72, 6)
)
probe = [1.0, 1.0, 1.0, 9.0]
center = median(probe)
mad = median(abs(value - center) for value in probe)
print(json.dumps({
    'source_bytes': len(source), 'source_sha256': hashlib.sha256(source).hexdigest(),
    'lines': len(lines), 'series_ids': len({line[:8].strip() for line in lines}),
    'first_raw_line': lines[0], 'second_series_first_line': next(line for line in lines if line.startswith('CAM021')),
    'terminators_999': counts['999'], 'zero_fields_literal_0': counts['0'],
    'zero_fields_literal_000': counts['000'],
    'zero_fields_numeric': sum(n for cell,n in counts.items() if cell and int(cell) == 0),
    'padded_or_unoccupied_slots': counts[''], 'probe': probe, 'probe_median': center,
    'probe_mad': mad, 'probe_arithmetic': sum(probe)/len(probe),
    'probe_weights': [1.0, 1.0, 1.0, 0.0], 'probe_biweight': 1.0,
}, indent=2))
