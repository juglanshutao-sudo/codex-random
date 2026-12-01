"""Create the two hand-specified lexical automata for RFC 8259 section 6."""
import json
from pathlib import Path

dest = Path(__file__).resolve().parent
digits = '0123456789'
start_digits = {'0': 'zero', **dict.fromkeys(digits[1:], 'integer')}
suffix = {'.': 'decimal', 'e': 'exp-lower', 'E': 'exp-upper'}
exp = {**dict.fromkeys(digits, 'power'), '+': 'exp-sign', '-': 'exp-sign'}
rows = {
    'start': {'-': 'sign', **start_digits}, 'sign': start_digits,
    'integer': {**dict.fromkeys(digits, 'integer'), **suffix}, 'zero': dict(suffix),
    'decimal': dict.fromkeys(digits, 'fraction'),
    'fraction': {**dict.fromkeys(digits, 'fraction'), 'e': 'exp-lower', 'E': 'exp-upper'},
    'exp-lower': exp, 'exp-upper': exp, 'exp-sign': dict.fromkeys(digits, 'power'),
    'power': dict.fromkeys(digits, 'power'), 'retired': {'+': 'integer'},
}
spec = {'alphabet': list('0123456789eE+.-'), 'states': list(rows), 'start': 'start',
        'accept': ['zero', 'integer', 'fraction', 'power'], 'transitions': rows}
for filename in ('json-number', 'leading-zero-regression'):
    if filename == 'leading-zero-regression':
        rows['zero'].update(dict.fromkeys(digits, 'integer'))
    (dest / (filename+'.json')).write_text(json.dumps(spec, indent=2)+'\n', encoding='utf-8')
