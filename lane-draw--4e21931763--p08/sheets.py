"""Self-contained print sheets and machine-readable traces of one freeze."""
import csv
import shutil
import tempfile
from html import escape
from pathlib import Path
from seeding import display, lane_order


def write_csv(path, headers, rows):
    with path.open('w',newline='',encoding='utf-8-sig') as stream:
        writer = csv.writer(stream, lineterminator='\n')
        writer.writerow(headers)
        writer.writerows(rows)


def export(book, checksum, out):
    if out.exists():
        raise FileExistsError(f'output exists; choose a new directory: {out}')
    temp = Path(tempfile.mkdtemp(dir=out.parent))
    try:
        render(book, checksum, temp)
        temp.rename(out)
    finally:
        if temp.exists():
            shutil.rmtree(temp)


def render(book, checksum, target):
    count, lanes = book['heats'], book['lanes']
    withdrawn = set(book['withdrawn'])
    active = len(book['entries'])-len(withdrawn)
    athletes = {a['id']:a for a in book['entries']}
    grid = {(s['heat'],s['lane']):member for member,s in book['slots'].items()}
    lane_numbers = sorted(lane_order(lanes))
    traces = []
    lookup = {member:(v['source'],i) for v in book['lots'].values() for i,member in enumerate(v['ids'],1)}
    for member,a in athletes.items():
        slot = book['slots'].get(member,{})
        traces.append([member,a['name'],a['club'],display(a['cs']),a['line'],*lookup.get(member,('', '')),
                       slot.get('rank'),slot.get('heat'),slot.get('in_heat'),slot.get('lane'),
                       'withdrawn' if member in withdrawn else 'active'])
    write_csv(target/'trace.csv',['id','name','club','time','csv_line','lot_source','lot_order',
                 'seed_rank','heat','in_heat','lane','status'], traces)
    write_csv(target/'changes.csv',['id','name','old_status','old_heat','old_lane','new_status','new_heat','new_lane'],book['changes'])
    event, session = escape(book['event']), escape(book['session'])
    stage = '直接决赛' if count==1 else '预赛'
    revision = f'R{book["revision"]:02d}'
    nav = ''.join(f'<a href="#h{h}" aria-label="第{h}组">{h:02d}</a>' for h in range(1,count+1))
    sections = []
    for h in range(1,count+1):
        rows = []
        occupancy = 0
        for lane in lane_numbers:
            member = grid.get((h,lane))
            a = athletes.get(member)
            if not a:
                rows.append(f'<tr class="empty"><td>{lane:02}</td><td>空道</td><td>—</td><td>—</td></tr>')
                continue
            scratched = member in withdrawn
            occupancy += int(not scratched)
            name = escape(a['name']) + (' <em>已退赛</em>' if scratched else '')
            rows.append(f'<tr class="{"scratch" if scratched else ""}"><td>{lane:02}</td><td>{name}</td><td>{escape(a["club"]) or "—"}</td><td>{display(a["cs"])}</td></tr>')
        sections.append(f'''<section id="h{h}"><div class="printhead">{session} · {event} · {stage} · {revision}</div>
<header><h2><span>第</span> {h:02d} <span>组</span></h2><b>{occupancy} 人出发</b></header>
<table><thead><tr><th>泳道</th><th>运动员</th><th>所属</th><th>报名成绩</th></tr></thead><tbody>{''.join(rows)}</tbody></table>
<footer><span>{book['rules']} · {lanes} 道池</span><span>{revision} / {checksum[:10]}</span></footer></section>''')
    template = Path(__file__).with_name('sheet.html').read_text(encoding='utf-8')
    from string import Template
    html = Template(template).substitute(event=event,session=session,revision=revision,stage=stage,count=count,
                         active=active,lanes=lanes,nav=nav,receipt=revision_panel(book,target),sections=''.join(sections),distance=book['distance'])
    (target/'index.html').write_text(html,encoding='utf-8')


def revision_panel(book, target):
    """A secretary's receipt for a modern issue, with machine-readable draw differences."""
    if book['format']=='lane-book/1':
        return ''
    inputs = book['inputs']
    revisions = {'scratch':'退赛留道','reseed':'重排空道','redraw':'更改抽签种子','freeze':'首次签发'}
    summary = f'R{book["revision"]:02} · {revisions[book["operation"]]}'
    info = []
    if book['reason']:
        info.append(('事由', book['reason']))
    if book['parent']:
        info.append(('前版 SHA-256',book['parent']))
    if book['previous_seed'] is not None:
        info.append(('前版种子',book['previous_seed']))
    info.append(('本版种子',book['seed']))
    if inputs:
        info.append(('报名原件', inputs['entries']['file']+' · '+inputs['entries']['sha256']))
        official = inputs['official_lots']
        if official:
            info.append(('裁判签序原件', official['reference']+' · '+official['file']+' · '+official['sha256']))
    else:
        info.append(('来源', '本系列从早期冻结件延续，初版未留存原件摘要。'))
    items = ''.join(f'<dt>{label}</dt><dd>{escape(value)}</dd>' for label,value in info)

    changed = []
    for member,name,old_status,old_h,old_l,new_status,new_h,new_l in book['changes']:
        old = cell_text(old_status,old_h,old_l)
        new = cell_text(new_status,new_h,new_l)
        changed.append(f'<li><strong>{escape(name)}</strong> · {old} → {new}</li>')
    if not changed:
        changed.append('<li>本版没有变更出发位置或退赛状态。</li>')
    ids = {a['id']:a['name'] for a in book['entries']}
    def member_label(member):
        return escape(ids[member])+' ('+escape(member)+')'
    lot_rows = []
    for label,lot in book['lots'].items():
        source = '裁判签序' if lot['source']=='official' else '种子抽签'
        order = ' → '.join(member_label(member) for member in lot['ids'])
        lot_rows.append(f'<li><strong>{escape(label)} · {source}</strong><br>{order}</li>')
    diffs = [f'<li>{escape(label)} · {member_label(member)} · 第 {old} 位 → 第 {new} 位</li>'
             for label,member,old,new in book['lot_changes']]
    write_csv(target/'lot-changes.csv',['time','id','name','old_order','new_order'],
              ([label,member,ids[member],old,new] for label,member,old,new in book['lot_changes']))
    draw_history = ('<h4>本版签位变化</h4><ul>'+''.join(diffs)+'</ul>') if diffs else ''
    lots = ('<h4>各并列组签序</h4><ul>'+''.join(lot_rows)+'</ul>') if lot_rows else ''
    return f'''<details class="issue"><summary>{summary} · 签发依据与变更</summary><div class="receipt">
    <h3>{summary}</h3><dl>{items}</dl><h4>道次与退赛变化</h4><ul>{''.join(changed)}</ul>
    {draw_history}{lots}<a href="lot-changes.csv" download>下载签位变更 CSV</a></div></details>'''


def cell_text(status, heat, lane):
    if heat is None:
        return '已退赛，释放原道'
    return f'{heat} 组 {lane} 道'+('（已退赛留道）' if status=='withdrawn' else '')
