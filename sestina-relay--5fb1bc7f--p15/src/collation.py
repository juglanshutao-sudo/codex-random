"""Trace a plan decision through the four manuscript readings and their surrounding verse."""
from html import escape
from .relay import LINES, WORD_KEYS, obligations, readout, check_line

FOCI = WORD_KEYS + ['envoi.profile']


def dependency(k, fields, focus):
    result = []
    for role, letter in obligations(k, fields):
        if ('word.' + letter == focus or (focus == 'envoi.profile' and k.startswith('VII.'))):
            result.append({'role': role, 'letter': letter, 'word': fields.get('word.' + letter)})
    return result


def collate(s, focus):
    """Include a line if ANY version binds it to this focus. Preserve absent vs explicitly empty."""
    original = s['base']['fields']
    values, credits, conflicts = readout(s)
    drafts = [(p, {**original, **p['entries']}) for p in s['packets']]
    decisions = {e['field']:e for e in s['history']}

    def versions(k):
        base = {'source':'底稿', 'author':None, 'value':original[k],
                'credits':s['base']['credits'][k], 'submitted':True}
        branches = [{'source':'分稿', 'author':p['author'], 'value':fields[k],
                     'submitted':k in p['entries'],
                     'credits':[p['author']] if k in p['entries'] and p['entries'][k] != original[k]
                     else s['base']['credits'][k]} for p,fields in drafts]
        accepted = {'source':'当前', 'author':None, 'value':values.get(k),
                    'submitted':k not in conflicts, 'credits':credits.get(k, []),
                    'decision': decisions.get(k)}
        return [base, *branches, accepted]

    rows = []
    sources = [original, *(fields for _,fields in drafts), values]
    for i,k in enumerate(LINES):
        links = [dependency(k, fields, focus) for fields in sources]
        if not any(links):
            continue
        readings = versions(k)
        for reading, link in zip(readings, links):
            reading['links'] = link
        required = obligations(k, values)
        if k in conflicts:
            state = '诗行待决'
        elif not required or any('word.'+letter not in values for _,letter in required):
            state = '方案待决'
        elif not links[-1]:
            state = '仅异稿关联'
        elif check_line(k,values):
            state = '待修'
        else:
            state = '符合'
        neighbors = [{'field':LINES[j], 'text':values.get(LINES[j])}
                     for j in (i-1,i+1) if 0 <= j < len(LINES)
                     and LINES[j].split('.')[0] == k.split('.')[0]]
        rows.append({'field':k,'status':state,'versions':readings,'context':neighbors,
                     'issues':check_line(k,values)})
    return {'title':s['base']['title'],'focus':focus,'plan':versions(focus),'rows':rows}


def version_line(v):
    label = v['author'] if v['source'] == '分稿' else v['source']
    qualifiers = []
    if v['source'] == '分稿' and not v['submitted']:
        qualifiers.append('未交此格，沿用底稿')
    if v['source'] == '当前':
        d = v['decision']
        if d:
            mode = {'edit':'改写','author':'选作者稿','base':'选底稿'}[d['mode']]
            qualifiers.append(mode + '／' + d['editor'])
        elif v['submitted']:
            qualifiers.append('自动合入')
    if v['credits']:
        qualifiers.append('署名 ' + '、'.join(v['credits']))
    for link in v.get('links', []):
        qualifiers.append(link['role'] + ' ' + link['letter'] + ' = ' + (link['word'] or '待决'))
    value = '〔待裁决〕' if v['value'] is None else (v['value'] or '〔空行〕')
    return label, ' · '.join(qualifiers), value


def text_edition(data):
    out = [f'《{data["title"]}》 · {data["focus"]} 对校',
           f'{len(data["rows"])} 个相关格 · {sum(r["status"] == "待修" for r in data["rows"])} 个待修']
    def readings(items):
        for v in items:
            label,note,content = version_line(v)
            out.append(f'  {label}〔{note}〕 {content}')
    readings(data['plan'])
    for r in data['rows']:
        out += ['', f'{r["field"]}　{r["status"]}']
        readings(r['versions'])
        for n in r['context']:
            out.append(f'  邻行 {n["field"]}　' + (n['text'] if n['text'] is not None else '〔待裁决〕'))
        out.extend('  ! ' + i for i in r['issues'])
    return '\n'.join(out) + '\n'


def html_edition(data):
    h = escape
    def table(items):
        body = []
        for v in items:
            label,note,content = version_line(v)
            body.append(f'<tr><th scope="row">{h(label)}</th><td>{h(content)}<small>{h(note)}</small></td></tr>')
        return '<table><tbody>' + ''.join(body) + '</tbody></table>'
    sections = []
    for r in data['rows']:
        neighbors = ''.join(f'<p><b>{h(n["field"])}</b> {h(n["text"] if n["text"] is not None else "〔待裁决〕")}</p>'
                            for n in r['context'])
        notes = ''.join(f'<p class="issue">{h(msg)}</p>' for msg in r['issues'])
        sections.append(f'<section id="s-{h(r["field"])}"><h2>{h(r["field"])} <em>{h(r["status"])}</em></h2>'
                        + table(r['versions']) + notes + f'<aside>同节邻行{neighbors}</aside></section>')
    jump = '　'.join(f'<a href="#s-{h(r["field"])}">{h(r["field"])}</a>' for r in data['rows'])
    return f'''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{h(data["title"])} · 版本对校</title><style>
*{{box-sizing:border-box}}body{{margin:0;background:#f2efe6;color:#202a26;font:16px/1.55 Georgia,"Noto Serif CJK SC",serif}}
main{{max-width:830px;padding:32px clamp(16px,6vw,58px);margin:auto;background:#fffdf6}}header{{border-bottom:2px solid #28524c}}
h1{{font-size:clamp(28px,5vw,42px);margin:.4em 0;color:#214b44}}header p,nav,small,th,em,aside{{font-family:Arial,"Noto Sans CJK SC",sans-serif}}
h2{{font-size:22px}}em,small{{font-size:13px;font-weight:normal;font-style:normal}}em{{margin-left:10px}}
table{{width:100%;border-collapse:collapse}}th,td{{vertical-align:top;padding:7px 0;text-align:left;border-top:1px solid #d1cdbf;overflow-wrap:anywhere}}
th{{width:21%;padding-right:12px;font-size:14px}}small{{display:block;color:#575749}}nav{{line-height:2}}a{{color:#17564f}}
aside{{padding:8px 12px;border-left:2px solid #b4a387;font-size:13px;color:#494b40}}aside p{{margin:3px 0}}section{{margin:26px 0}}
.issue{{color:#913c28}}@media print{{body,main{{background:white}}section{{break-inside:avoid}}nav{{display:none}}}}
</style><main><header><p>Sestina Relay · 版本对校</p><h1>{h(data['title'])}</h1>
<p>{h(data['focus'])} · {len(data['rows'])} 个相关格 · {sum(r['status']=='待修' for r in data['rows'])} 个待修</p></header>
<h2>方案裁决</h2>{table(data['plan'])}<nav aria-label="相关格位">{jump}</nav>{''.join(sections)}</main></html>'''
