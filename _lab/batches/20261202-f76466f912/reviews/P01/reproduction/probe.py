"""Run from any directory with the project path as the single argument."""
from fractions import Fraction
import json
from pathlib import Path
import subprocess
import sys
import tempfile

project = Path(sys.argv[1]).resolve()
# A three-way block estimates any internal pair with variance 2. Duplicate
# blocks halve it. Singleton blocks contribute no within-block information.
with tempfile.TemporaryDirectory() as tmp:
    source = Path(tmp, 'design.json')
    source.write_text(json.dumps({'treatments': list('ABCD'), 'blocks':
        {'u': list('ABC'), 'v': list('ABC'), 'a': ['A'], 'd': ['D']}}))
    result = json.loads(subprocess.check_output([sys.executable,'-B',str(project/'aftershock.py'),
        'audit',str(source),'--pair','A','B','--json']))
    for case in result['cases']:
        factor = 2 if case['lost'] in ('u', 'v') else 1
        assert case['estimable'] == 3
        for row in case['pairs']:
            if 'D' in row['pair']:
                assert row['variance_factor'] is None
            else:
                assert Fraction(row['variance_factor']) == factor
        print('lost', case['lost'], 'within ABC', factor, 'pairs involving D unestimable')
