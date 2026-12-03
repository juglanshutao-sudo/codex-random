"""Compare canonical products in a fresh run with the frozen evidence."""
import csv
import gzip
import json
from pathlib import Path
import sys
import numpy as np

reference, current = map(Path, sys.argv[1:3])
for actual in sorted(current.iterdir()):
    expected = reference/actual.name
    if actual.suffix=='.csv':
        if not expected.is_file():
            expected = expected.with_suffix('.csv.gz')
        def rows(path):
            reader = gzip.open if path.suffix=='.gz' else open
            with reader(path,'rt') as handle:
                return [{k:v for k,v in row.items() if k not in ('seconds','all_seconds','init_ms')}
                        for row in csv.DictReader(handle)]
        first, second = rows(actual), rows(expected)
        assert first==second,actual.name
        print(actual.name,len(first),'rows identical excluding timing')
    elif actual.suffix=='.npz':
        with np.load(actual) as a, np.load(expected) as b:
            assert set(a.files)==set(b.files)
            for k in a.files:
                assert np.array_equal(a[k],b[k]),k
                print(actual.name,k,a[k].shape,'exact equality')
    elif actual.suffix=='.json':
        first,second = [json.loads(path.read_text()) for path in (actual,expected)]
        for data in first,second:
            data.pop('elapsed_seconds',None)
            if isinstance(data.get('example'),dict): data['example'].pop('init_ms',None)
        assert first==second,actual.name
        print(actual.name,'identical excluding timing')
    else:
        assert actual.read_bytes()==expected.read_bytes(),actual.name
        print(actual.name,'byte identical')
