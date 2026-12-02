"""Produce the self-contained printable inspection sheet."""
from html import escape
import json
from pathlib import Path


def render(plan):
    content = Path(__file__).with_name('sheet.html').read_text(encoding='utf-8')
    stats = [
        ('落针', str(sum(r['needle_drops'] for r in plan['runs'])), '针'),
        ('连针区', str(len(plan['runs'])), '区'),
        ('复走', f"{sum(r['repeat_mm'] for r in plan['runs']):.1f}", 'mm'),
        ('空移', f"{sum(r['jump_mm'] for r in plan['runs']):.1f}", 'mm')]
    color_rows = []
    for i,t in enumerate(plan['threads'],1):
        runs=[r for r in plan['runs'] if r['thread']==i]
        n=sum(r['needle_drops'] for r in runs)
        color_rows.append(f'<li><b class="swatch" style="--sw:{t["hex"]}"></b><span>{i:02d}　{escape(t["name"])}</span><small>{len(runs)} 区 · {n} 针</small></li>')
    positions={}
    for n,c in enumerate(plan['commands'],1):
        if c['op'] in ('JUMP','ANCHOR'):
            positions.setdefault(c['run'],n)
    run_rows=[]
    for r in plan['runs']:
        i=r['run']
        color=escape(plan['threads'][r['thread']-1]['name'])
        run_rows.append(f'<tr><td><button data-seek="{positions[i]}" aria-label="定位到第 {i} 区">{i:02d} ↗</button></td><td>{color}</td><td>{r["jump_mm"]:.1f}</td><td>{r["repeat_mm"]:.1f}</td><td>{r["needle_drops"]}</td></tr>')
    context=dict(runs=''.join(run_rows),title=escape(plan['name']),hoop=' × '.join(f'{v:g}' for v in plan['hoop_mm']),
                 step=f"{plan['max_stitch_mm']:g}",count=str(len(plan['commands'])),
                 stats=''.join(f'<div><dt>{a}</dt><dd>{b}<small>{c}</small></dd></div>' for a,b,c in stats),
                 colors=''.join(color_rows),
                 plan=json.dumps(plan,ensure_ascii=False,separators=(',',':')).replace('<','\\u003c').replace('>','\\u003e').replace('&','\\u0026'))
    # Substitute once so arbitrary user titles can contain the template markers.
    import re
    return re.sub(r'@@([a-z]+)@@',lambda m:context[m[1]],content)
