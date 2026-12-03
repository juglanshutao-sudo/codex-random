"""Compare preflight evidence across editions by stable point IDs and grid tracks."""
import argparse
import json
import tempfile
from pathlib import Path
from html import escape
from proof import analyze,render

def index(path):
    _,_,items,manual,rows=analyze(path)
    names={i[0]: ('point',i[0]) if i[1]=='point' else ('grid',i[4],i[5] or i[0]) for i in items}
    by_key={}
    for i,r in enumerate(rows):
        key=tuple(sorted((names[r['ids'][0]],names[r['ids'][1]]),key=str))
        previous=by_key.get(key)
        if previous is None or r['gap_mm']<previous[1]['gap_mm']:
            by_key[key]=(i,r)
    return by_key,manual,rows

def compare(before,after,out,medium):
    if out.exists(): raise FileExistsError(out)
    a,ma,ra=index(before)
    b,mb,rb=index(after)
    keys=list(dict.fromkeys(list(a)+list(b)))
    pairs=[]
    for key in keys:
        old=a.get(key)
        new=b.get(key)
        record={'members':key,'before':old,'after':new}
        if old and new: record['delta_mm']=new[1]['gap_mm']-old[1]['gap_mm']
        pairs.append(record)
    def show(side,record):
        item=record[side]
        if item is None:return '<p>未能按标识对应</p>'
        i,r=item
        return f'<a href="{side}/index.html#pair-{i}">{r["gap_mm"]:.3f} mm</a><small>'+escape(' / '.join(r['ids']))+'</small>'
    def card(r):
        old,new=r['before'],r['after']
        names='　×　'.join(str(v[-1]) for v in r['members'])
        delta=r.get('delta_mm')
        change=f'{delta:+.3f} mm' if delta is not None else '人工匹配'
        rule=(old or new)[1]
        return f'<article><header><b>{escape(names)}</b><strong>{change}</strong></header><p>{rule["strength"]} {rule["limit_mm"]} mm　§{rule["rule"]}</p><div><section>修改前{show("before",r)}</section><section>修改后{show("after",r)}</section></div></article>'
    primary=[r for r in pairs if any(v and v[1]['below'] for v in (r['before'],r['after']))]
    added=[s for s in mb if s not in ma]
    html='''<!doctype html><html lang="zh"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>改版净距对照</title><style>*{box-sizing:border-box}body{max-width:920px;margin:auto;padding:clamp(18px,5vw,55px);font:16px/1.55 system-ui;color:#183d40;background:#f5f3ec}h1{font:bold clamp(36px,6vw,62px)/1.12 serif;margin:.3em 0}h2{margin-top:1.6em}article{padding:16px 0;border-top:1px solid #9cafa8}article header,article div,.maps{display:flex;gap:15px;justify-content:space-between}article section, .maps a{flex:1;min-width:0}article p,small{color:#465e5d;margin:.2em 0}small,section a{display:block;overflow-wrap:anywhere}a{color:#14605b}section a{font-size:23px;font-weight:bold}strong{white-space:nowrap;color:#386359}img{width:100%;height:135px;display:block;background:white}a:focus-visible,summary:focus-visible{outline:3px solid #a84323}</style>'''
    html+=f'<p>教学触图　/　{escape(medium)}</p><h1>改版净距对照</h1><p>低于阈值的元素对从 <b>{sum(r["below"] for r in ra)}</b> 对变为 <b>{sum(r["below"] for r in rb)}</b> 对。新增 {len(added)} 项人工复核。</p><div class="maps"><a href="before/index.html"><img src="before/proof.svg" alt="修改前见证总览">原图校样</a><a href="after/index.html"><img src="after/proof.svg" alt="修改后见证总览">修改校样</a></div><h2>涉及不足的几何关系</h2><p>点击毫米数可查看对应见证。同一网线分段后，取各段与原点符号之间的最小净距。</p>'+(''.join(card(r) for r in primary) or '<p>两版均无低于阈值的关系。</p>')+'<h2>新增人工复核</h2><ul>'+''.join('<li>'+escape(x)+'</li>' for x in added)+'</ul><details><summary>其他关系（含无法按标识对应项）</summary>'+''.join(card(r) for r in pairs if r not in primary)+'</details><p><a href="comparison.json">下载两版见证坐标和差值</a></p></html>'
    # Stage the entire handoff so both reports exist when the comparison appears.
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        dest=Path(tmp)/'report'
        dest.mkdir()
        render(before,dest/'before',medium)
        render(after,dest/'after',medium)
        (dest/'index.html').write_text(html)
        (dest/'comparison.json').write_text(json.dumps(dict(pairs=pairs,manual_before=ma,manual_after=mb),ensure_ascii=False,indent=2))
        dest.rename(out)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('before','after','output'): parser.add_argument(name,type=Path)
    parser.add_argument('--medium',default='微胶囊纸')
    args=parser.parse_args()
    compare(args.before,args.after,args.output,args.medium)
