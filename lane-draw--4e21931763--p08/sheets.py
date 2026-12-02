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
                         active=active,lanes=lanes,nav=nav,sections=''.join(sections),distance=book['distance'])
    (target/'index.html').write_text(html,encoding='utf-8')
