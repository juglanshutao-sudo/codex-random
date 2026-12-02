"""Self-contained consistency checks for a saved glyph-relay/1 audit report."""
from collections import Counter
from hashlib import sha256
import re

def require(condition, message):
    if not condition:
        raise ValueError(f'inconsistent report: {message}')

def span(value, expected):
    return (isinstance(value, list) and all(type(x) is int for x in value)
            and value == expected)

def check_report(report):
    fonts, rows, runs = report['fonts'], report['clusters'], report['runs']
    require(isinstance(fonts,list) and fonts, 'fonts must be a nonempty list')
    ids = []
    for index, face in enumerate(fonts):
        require(face['id'] == f'F{index+1}', f'fonts[{index}].id is out of order')
        require(isinstance(face['file'], str) and isinstance(face['sha256'],str)
                and re.fullmatch('[a-f0-9]{64}',face['sha256']), f'fonts[{index}] identity')
        ids.append(face['id'])
    require(isinstance(rows,list) and isinstance(runs,list), 'clusters and runs must be lists')
    scalar = byte = cursor = 0
    counts = Counter()
    text_digest = sha256()
    for index, row in enumerate(rows):
        who = f'clusters[{index}]'
        text = row['text']
        require(isinstance(text,str) and text, f'{who}.text must be nonempty')
        raw = text.encode()
        require(type(row['index']) is int and row['index'] == index, f'{who}.index')
        require(span(row['scalars'], [scalar,scalar+len(text)]), f'{who}.scalars range')
        require(span(row['utf8'], [byte,byte+len(raw)]), f'{who}.utf8 range')
        require(row['codes'] == [f'U+{ord(c):04X}' for c in text], f'{who}.codes mismatch')
        text_digest.update(raw)
        scalar += len(text)
        byte += len(raw)
        status, font, candidates = row['status'], row['font'], row['candidates']
        require(status in {'layout','cmap-candidate','missing'}, f'{who}.status')
        require(isinstance(candidates,list), f'{who}.candidates')
        if status == 'cmap-candidate':
            require(font in ids, f'{who}.font is unknown')
            expected_ids = ids[:ids.index(font)+1]
        else:
            require(font is None, f'{who}.font must be null')
            expected_ids = ids if status == 'missing' else []
        require([c['font'] for c in candidates] == expected_ids, f'{who}.candidates font order')
        for candidate in candidates:
            require(isinstance(candidate['gaps'], list) and isinstance(candidate['covered'], list),
                    f'{who}.candidates evidence')
            require(bool(candidate['gaps']) == (candidate['font'] != font), f'{who}.candidates gaps')
        counts[status] += 1
    require(text_digest.hexdigest() == report['text_sha256'], 'text_sha256 differs from cluster text')
    previous_key = None
    for index, run in enumerate(runs):
        who = f'runs[{index}]'
        start,end = run['clusters']
        require(span(run['clusters'], [cursor,end]) and 0 <= start < end <= len(rows),
                f'{who}.clusters range must begin at {cursor} and end within {len(rows)}')
        font, status = run['font'], run['status']
        require(font is None or font in ids, f'{who}.font is unknown')
        key = (font,status)
        require(key != previous_key, f'{who} adjacent runs must be merged')
        require(all((row['font'],row['status']) == key for row in rows[start:end]),
                f'{who} differs from cluster font or status')
        for name in ('utf8','scalars'):
            require(span(run[name],[rows[start][name][0],rows[end-1][name][1]]), f'{who}.{name} range')
        previous_key = key
        cursor = end
    require(cursor == len(rows), 'runs do not cover all clusters')
    expected = dict(clusters=len(rows), runs=len(runs), candidate=counts['cmap-candidate'],
                    missing=counts['missing'], layout=counts['layout'])
    summary = report['summary']
    require(isinstance(summary,dict) and all(type(summary.get(k)) is int and summary[k] == v
            for k,v in expected.items()), 'summary differs from cluster and run counts')
