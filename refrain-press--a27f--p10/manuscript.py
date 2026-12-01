"""A closed Western pantoum. Stable mother lines and occurrence-local readings."""
import hashlib
import html
import json
import re
from pathlib import Path

CORPUS = Path(__file__).with_name('corpus')
THEMES = ('ferry', 'kitchen', 'radio')
FORMAT = 'refrain-press/1'


def line(value, name):
    if (not isinstance(value, str) or not value.strip()
            or len(value.splitlines()) != 1 or value.splitlines()[0] != value
            or any(ord(c) < 32 for c in value)):
        raise ValueError(f'{name} must be one nonblank line')
    return value


def theme_data(name):
    if name not in THEMES:
        raise ValueError(f'unknown theme {name!r}')
    return json.loads((CORPUS / (name + '.json')).read_text(encoding='utf-8'))


def choice(theme, seed, index, alternatives):
    key = json.dumps([theme, seed, index], ensure_ascii=False).encode('utf-8')
    return alternatives[int.from_bytes(hashlib.sha256(key).digest(), 'big') % len(alternatives)]


def make(texts, title, language='und', theme=None, seed=None):
    book = dict(format=FORMAT, title=title, language=language, theme=theme, seed=seed,
                lines=[dict(text=text, locked=False) for text in texts], variants={})
    validate(book)
    return book


def generated(theme, seed, title=None):
    bank = theme_data(theme)
    texts = [choice(theme, seed, i, role) for i, role in enumerate(bank['roles'])]
    return make(texts, title if title is not None else bank['title'], bank['language'], theme, seed)


def grid(book):
    count = len(book['lines']) // 2
    rows = [[0, 1, 2, 3]]
    for stanza in range(1, count):
        if stanza == count - 1:
            second, fourth = 2, 0
        else:
            second, fourth = 2 * stanza + 2, 2 * stanza + 3
        rows.append([rows[-1][1], second, rows[-1][3], fourth])
    return rows


def location(rows, position):
    match = re.fullmatch(r'([1-9][0-9]*)\.([1-4])', position)
    if not match or int(match[1]) > len(rows):
        raise ValueError(f'position {position!r} must be stanza.line within 1.1–{len(rows)}.4')
    return int(match[1])-1, int(match[2])-1


def source_index(book, target):
    if re.fullmatch(r'L[1-9][0-9]*', target):
        i = int(target[1:])-1
        if i >= len(book['lines']):
            raise ValueError(f'no mother line {target}')
        return i
    rows = grid(book)
    s, l = location(rows, target)
    return rows[s][l]


def validate(book):
    keys = {'format', 'title', 'language', 'theme', 'seed', 'lines', 'variants'}
    if not isinstance(book, dict) or set(book) != keys or book['format'] != FORMAT:
        raise ValueError('unsupported manuscript format or unexpected fields')
    line(book['title'], 'title')
    lang = line(book['language'], 'language')
    if not re.fullmatch(r'[A-Za-z]{2,8}(?:-[a-zA-Z0-9]{1,8})*', lang):
        raise ValueError('invalid language tag')
    pool=book['lines']
    if not isinstance(pool,list) or len(pool)<4 or len(pool)%2:
        raise ValueError('a closed pantoum needs an even number of mother lines, at least four')
    for i, item in enumerate(pool,1):
        if not isinstance(item,dict) or set(item) != {'text','locked'} or type(item['locked']) is not bool:
            raise ValueError(f'invalid mother line L{i}')
        line(item['text'],f'L{i}')
    if book['theme'] is None:
        if book['seed'] is not None:
            raise ValueError('handwritten manuscripts have no seed')
    elif (book['theme'] not in THEMES or not isinstance(book['seed'],str)
          or len(pool) != len(theme_data(book['theme'])['roles'])):
        raise ValueError('unsupported theme, seed or theme length')
    if not isinstance(book['variants'],dict):
        raise ValueError('invalid variants table')
    rows=grid(book)
    for pos, variant in book['variants'].items():
        location(rows,pos)
        if not isinstance(variant,dict) or set(variant) != {'text','why','against'}:
            raise ValueError(f'invalid variant at {pos}')
        for key, value in variant.items():
            line(value,f'{pos} {key}')


def occurrences(book):
    for s, row in enumerate(grid(book),1):
        for l, i in enumerate(row,1):
            pos = f'{s}.{l}'
            source = book['lines'][i]
            variant = book['variants'].get(pos)
            yield dict(position=pos,source=f'L{i+1}',mother=source['text'],locked=source['locked'],
                       text=variant['text'] if variant else source['text'],variant=variant)


def trace(book, target=None):
    source = None if target is None else f'L{source_index(book,target)+1}'
    return [r for r in occurrences(book) if source is None or r['source']==source]


def verse(book):
    words = [r['text'] for r in occurrences(book)]
    return [words[i:i+4] for i in range(0,len(words),4)]


def reading(book):
    return book['title']+'\n\n'+'\n\n'.join('\n'.join(row) for row in verse(book))+'\n'


def printable(book):
    title=html.escape(book['title'])
    stanzas='\n'.join('<p class="stanza">'+'<br>\n'.join(map(html.escape,row))+'</p>' for row in verse(book))
    return f'''<!doctype html>
<html lang="{html.escape(book['language'],quote=True)}"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<style>
* {{box-sizing:border-box}} body {{margin:3rem auto;padding:0 1.5rem;max-width:46rem;color:#23201b;background:#faf8f2;font:1.1rem/1.65 Georgia,"Noto Serif CJK SC",serif}}
h1 {{font-size:clamp(1.5rem,5vw,2.45rem);font-weight:normal;line-height:1.2;margin-bottom:2rem}}
.stanza {{break-inside:avoid;margin:0 0 1.35rem;overflow-wrap:anywhere;white-space:pre-wrap}}
@page {{margin:20mm}} @media print {{body {{background:white;color:black;margin:0;padding:0;font-size:12pt;max-width:100%}} h1 {{break-after:avoid}}}}
</style><main><h1>{title}</h1>
{stanzas}
</main></html>
'''


def revise(book, target, text):
    i=source_index(book,target)
    book['lines'][i].update(text=line(text,'replacement'),locked=True)


def vary(book, pos, text, why):
    rows=grid(book)
    s,l=location(rows,pos)
    mother=book['lines'][rows[s][l]]['text']
    book['variants'][pos]=dict(text=line(text,'variant'),why=line(why,'reason'),against=mother)


def reseed(book, seed):
    if book['theme'] is None:
        raise ValueError('reseed requires a theme manuscript')
    bank=theme_data(book['theme'])
    for i, entry in enumerate(book['lines']):
        if not entry['locked']:
            entry['text']=choice(book['theme'],seed,i,bank['roles'][i])
    book['seed']=seed
