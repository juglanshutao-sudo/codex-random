"""Offline, field-addressed three-way merge for a fixed-form manuscript."""
from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from copy import deepcopy

PRODUCT = 'sestina-relay/1'
LETTERS = 'ABCDEF'
STANZAS = ['I', 'II', 'III', 'IV', 'V', 'VI', 'VII']
ORDERS = ['ABCDEF']
for _ in range(5):
    last = ORDERS[-1]
    ORDERS.append(''.join(last[i] for i in [5, 0, 4, 1, 3, 2]))
# The left letter must occur before the final token, the right at line end.
PROFILES = {'BE-DC-FA': ('BE', 'DC', 'FA'), 'FB-DA-EC': ('FB', 'DA', 'EC'), 'AB-CD-EF': ('AB', 'CD', 'EF')}
LINES = [f'{s}.{n}' for s in STANZAS for n in range(1, 4 if s == 'VII' else 7)]
WORD_KEYS = ['word.' + c for c in LETTERS]
FIELDS = WORD_KEYS + ['envoi.profile'] + LINES
TOKEN = re.compile(r"[^\W_]+(?:[’'‐‑-][^\W_]+)*", re.UNICODE)


def require(test, msg):
    if not test:
        raise ValueError(msg)


def ident(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False,
                                    separators=(',', ':')).encode()).hexdigest()


def literal(value, *, empty=False, label='文字'):
    require(isinstance(value, str) and (empty or value.strip()) and len(value) <= 2000,
            f'{label} 应为单行文字，最多 2000 字符')
    require(not any(unicodedata.category(c) in ('Cc', 'Cs', 'Zl', 'Zp') for c in value),
            f'{label} 不能含控制符或换行')
    return value


def canon(text):
    return unicodedata.normalize('NFC', text).casefold().translate(str.maketrans("’‐‑", "'--"))


def tokens(text):
    return TOKEN.findall(canon(text))


def envelope(kind, **items):
    return {'format': PRODUCT, 'kind': kind, **items}


def header(obj, kind):
    require(isinstance(obj, dict) and obj.get('format') == PRODUCT and obj.get('kind') == kind,
            f'需要 {PRODUCT} 格式的 {kind} 文件')


def words_ok(words):
    require(all(TOKEN.fullmatch(canon(w)) for w in words), '词尾必须各为一个独立词')
    require(len({canon(w) for w in words}) == 6, '六个词尾必须各不相同')


def field_ok(key, value):
    literal(value, empty=key in LINES, label=key)
    if key == 'envoi.profile':
        require(value in PROFILES, f'未知收束式 {value}，支持 ' + ', '.join(PROFILES))
    if key in WORD_KEYS:
        require(TOKEN.fullmatch(canon(value)), f'{key} 需要一个完整词')


def base_ok(b):
    header(b, 'baseline')
    literal(b.get('title'), label='诗题')
    require(isinstance(b.get('fields'), dict) and set(b['fields']) == set(FIELDS), '基线格位不全')
    require(isinstance(b.get('credits'), dict) and set(b['credits']) == set(FIELDS), '缺少基线署名')
    for k in FIELDS:
        field_ok(k, b['fields'][k])
        credit = b['credits'][k]
        require(isinstance(credit, list) and credit and all(literal(v) for v in credit), '署名不全')
    words_ok([b['fields'][k] for k in WORD_KEYS])
    return b


def baseline(title, words, profile, author):
    require(len(words) == 6, '需要六个词，按 A 至 F 顺序')
    fields = dict.fromkeys(FIELDS, '')
    fields.update(zip(WORD_KEYS, words))
    fields['envoi.profile'] = profile
    return base_ok(envelope('baseline', title=title, fields=fields,
                            credits={k: [author] for k in FIELDS}))


def deal(b, author, parts):
    base_ok(b)
    present = set(parts)
    require(present and present <= set(STANZAS + ['plan', 'all']), '分稿范围须为 I 到 VII、plan 或 all')
    keys = [k for k in FIELDS if 'all' in present or k.split('.')[0] in present
            or ('plan' in present and k not in LINES)]
    return envelope('packet', baseline=ident(b), author=literal(author),
                    entries={k: b['fields'][k] for k in keys},
                    guide={'title': b['title'], 'words': dict(zip(LETTERS, (b['fields'][k] for k in WORD_KEYS))),
                           'stanzas': dict(zip(STANZAS[:6], ORDERS)), 'envoi': b['fields']['envoi.profile']})


def check_packet(b, p):
    header(p, 'packet')
    literal(p.get('author'), label='作者')
    require(p.get('baseline') == ident(b), '分稿的基线指纹不符')
    require(isinstance(p.get('entries'), dict) and p['entries']
            and set(p['entries']) <= set(FIELDS), '分稿含未知格位或为空')
    for k, v in p['entries'].items():
        field_ok(k, v)


def merge(b, packets):
    base_ok(b)
    by_author = {}
    for p in packets:
        check_packet(b, p)
        author = p['author']
        require(author not in by_author or by_author[author] == p,
                f'{author} 提交两份不同分稿，请使用独立署名或整理文件')
        by_author[author] = deepcopy(p)
    require(1 <= len(by_author) <= 2, '每轮归并接受一至两位作者，可另开下一轮')
    return envelope('session', base=deepcopy(b), packets=[by_author[a] for a in sorted(by_author)],
                    history=[])


def alternatives(s, k):
    old = s['base']['fields'][k]
    return [(p['author'], p['entries'][k]) for p in s['packets']
            if k in p['entries'] and p['entries'][k] != old]


def check_event(s, event):
    require(isinstance(event, dict) and event.get('field') in FIELDS, '归档含未知裁决格位')
    k = event['field']
    literal(event.get('editor'), label='裁决者')
    mode = event.get('mode')
    require(mode in ('base', 'author', 'edit'), '裁决模式有误')
    field_ok(k, event.get('value'))
    if mode == 'base':
        require(event['value'] == s['base']['fields'][k], '基线裁决不一致')
    if mode == 'author':
        require(any(p['author'] == event.get('source') and k in p['entries'] and
                    p['entries'][k] == event['value'] for p in s['packets']), '作者裁决不一致')


def session_ok(s):
    header(s, 'session')
    require(isinstance(s.get('packets'), list), '缺少作者分稿')
    reconstructed = merge(s.get('base'), s['packets'])
    require(s['packets'] == reconstructed['packets'], '分稿重复或顺序损坏')
    require(isinstance(s.get('history'), list), '缺少裁决记录')
    require(isinstance(s.get('withdrawn', []), list), '撤销记录损坏')
    for e in s['history'] + s.get('withdrawn', []):
        check_event(s, e)
    return s


def readout(s):
    decisions = {e['field']: e for e in s['history']}
    values, credits, conflicts = {}, {}, {}
    for k in FIELDS:
        old = s['base']['fields'][k]
        changes = alternatives(s, k)
        e = decisions.get(k)
        if e:
            values[k] = e['value']
            credits[k] = (s['base']['credits'][k] if e['mode'] == 'base' else
                          [e['source']] if e['mode'] == 'author' else [e['editor']])
        elif len({v for _, v in changes}) > 1:
            conflicts[k] = {'base': old, 'authors': dict(changes)}
        elif changes:
            values[k], credits[k] = changes[0][1], [a for a, _ in changes]
        else:
            values[k], credits[k] = old, s['base']['credits'][k]
    return values, credits, conflicts


def decide(s, key, editor, mode, arg=None):
    require(key in FIELDS, f'未知格位 {key}')
    e = dict(field=key, mode=mode, editor=editor)
    if mode == 'base':
        e['value'] = s['base']['fields'][key]
    elif mode == 'author':
        authors = {p['author']: p['entries'] for p in s['packets']}
        require(arg in authors and key in authors[arg], f'作者分稿没有 {key}')
        e.update(value=authors[arg][key], source=arg)
    else:
        e['value'] = arg
    check_event(s, e)
    s['history'].append(e)


def obligations(k, values):
    stanza, line = k.split('.')
    i = int(line) - 1
    if stanza == 'VII':
        profile = PROFILES.get(values.get('envoi.profile'))
        if not profile:
            return []
        inner, end = profile[i]
        return [('行内', inner), ('末词', end)]
    return [('末词', ORDERS[STANZAS.index(stanza)][i])]


def check_line(k, values):
    if k not in values:
        return []
    roles = obligations(k, values)
    if not roles:
        return []
    pieces = tokens(values[k])
    if not pieces:
        return [f'{k} 缺诗行']
    issues = []
    for role, letter in roles:
        word = values.get('word.' + letter)
        if not word:
            continue
        if role == '末词' and canon(word) != pieces[-1]:
            issues.append(f'{k} 末词应为 {word}（实为 {pieces[-1]}）')
        if role == '行内' and canon(word) not in pieces[:-1]:
            issues.append(f'{k} 行内缺 {word}（须在末词前独立出现）')
    return issues


def diagnostics(values):
    errors = []
    if all(k in values for k in WORD_KEYS):
        try:
            words_ok([values[k] for k in WORD_KEYS])
        except ValueError as err:
            errors.append(str(err))
    for k in LINES:
        errors.extend(check_line(k, values))
    return errors


def finalize(s):
    values, credits, conflicts = readout(s)
    errors = diagnostics(values)
    require(not conflicts and not errors,
            f'不能定稿：{len(conflicts)} 个待决格，{len(errors)} 项校验错误。运行 status 查看。')
    return base_ok(envelope('baseline', title=s['base']['title'], fields=values, credits=credits))
