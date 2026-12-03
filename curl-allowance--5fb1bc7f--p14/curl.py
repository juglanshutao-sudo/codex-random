#!/usr/bin/env python3
"""Curl Allowance: an offline quilling kit compiler."""
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
from model import InputError, FAMILY, ORIGIN, STATUS, compile_score


def read_score(path):
    def unique(pairs):
        d={}
        for key,val in pairs:
            if key in d:
                raise InputError("JSON 键重复："+key)
            d[key]=val
        return d
    return json.loads(Path(path).read_text(encoding='utf-8-sig'),object_pairs_hook=unique)


def dump(obj):
    return json.dumps(obj,ensure_ascii=False,indent=2,allow_nan=False)+'\n'


def write_new(path,obj):
    if path.exists():
        raise InputError("目标文件已存在，请指定新的保存名："+str(path))
    with path.open('x',encoding='utf-8') as f:
        f.write(dump(obj))


def csvfile(path,rows):
    with path.open('w',encoding='utf-8-sig',newline='') as f:
        csv.writer(f).writerows(rows)


def tables(folder,s,plan):
    bom=[['件号','批次','造型','数量','长度下界_mm','长度上界_mm','预裁_mm','每件切损_mm','依据','超样本直径跨度']]
    import math
    for p in plan['parts']:
        bom.append([p['id'],p['batch'],FAMILY[p['shape']],s['kits'],math.floor(p['length_low_mm']*1000)/1000,
                    math.ceil(p['length_high_mm']*1000)/1000,p['cut_mm'],p['kerf_mm'],
                    ORIGIN.get(p['origin'],'理想紧卷'),'是' if p['extrapolated'] else '否'])
    csvfile(folder/'materials.csv',bom)
    rows=[['纸批','原条','单件','裁段起点_mm','裁段终点_mm','切损终点_mm','原条长度_mm','本条最终余长_mm','余料状态','排料状态']]
    for batch,g in plan['groups'].items():
        if g['status']!='packed':
            rows.append([batch,'','','','','','','','',STATUS[g['status']]])
        for stock in g.get('stocks',[]):
            for c in stock['cuts'] or [{}]:
                rows.append([batch,stock['id'],c.get('unit',''),c.get('start_mm',''),c.get('end_mm',''),c.get('kerf_end_mm',''),
                             stock['length_mm'],stock['remaining'],stock['offcut_kind'],STATUS[g['status']]])
    csvfile(folder/'cuts.csv',rows)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


FILES=('score.json','plan.json','materials.csv','cuts.csv','kit.pdf','placement.svg')


def export(folder,s,plan,limit):
    from printkit import write_print
    if folder.exists() or folder.is_symlink():
        raise InputError("导出目标已存在，请选择新目录："+str(folder))
    if not folder.parent.is_dir():
        raise InputError("请先建立导出目录的上级目录")
    with tempfile.TemporaryDirectory(prefix='.curl-',dir=folder.parent) as tmp:
        staged=Path(tmp)/'kit'
        staged.mkdir()
        (staged/'score.json').write_text(dump(s),encoding='utf-8')
        (staged/'plan.json').write_text(dump(plan),encoding='utf-8')
        tables(staged,s,plan);write_print(staged,s,plan)
        (staged/'manifest.json').write_text(dump(dict(schema="curl-bundle/1",limit=limit,
                 sha256={f:digest(staged/f) for f in FILES})),encoding='utf-8')
        os.rename(staged,folder)


def reopen(folder):
    import fitz
    from printcheck import validate_print_pair
    mf=read_score(folder/'manifest.json')
    if not isinstance(mf,dict) or mf.get('schema')!='curl-bundle/1' or not isinstance(mf.get('sha256'),dict):
        raise InputError("清单版本或哈希记录无效")
    for name in FILES:
        if digest(folder/name)!=mf['sha256'].get(name):
            raise InputError("归档文件的 SHA-256 不符："+name)
    s=read_score(folder/'score.json')
    lim=mf.get('limit')
    if type(lim) is not int or not 1<=lim<=2000000:raise InputError('归档搜索预算无效')
    p=compile_score(s,lim)
    if json.loads(dump(p))!=read_score(folder/'plan.json'):
        raise InputError("项目重算与已存排料不一致")
    with fitz.open(folder/'kit.pdf') as doc:
        assert_pages=all(abs(page.rect.width-210*72/25.4)<.1 and abs(page.rect.height-297*72/25.4)<.1 for page in doc)
        if not assert_pages or len(doc)<4:raise InputError("印样页数或纸张尺寸异常")
        pages=len(doc)
    values=validate_print_pair(folder/'kit.pdf',folder/'placement.svg')
    print(f"项目复开通过：{len(FILES)} 项文件指纹匹配，重新求解一致，A4 印样 {pages} 页；"
          f"PDF / SVG 校尺 {values[0]:.3f} / {values[1]:.3f} mm。")
    return s,p


def report(s,p):
    # Core planning works with only the Python standard library.
    print(f"{s['title']}  |  {s['kits']} 套 × {len(s['parts'])} 件  |  {STATUS[p['status']]}")
    for b in s['batches']:
        for group,c in b['calibration'].items():
            print(f"  {b['id']} / {group}: {ORIGIN[c['origin']]}，{c['date']}，{len(c['samples'])} 个样卷。{c['source']}")
    for k,g in p['groups'].items():
        if g['status']=='packed':
            print(f"  {k}: 已排 {sum(len(x['units']) for x in g['stocks'])} 件，启用 {sum(bool(x['units']) for x in g['stocks'])}/{len(g['stocks'])} 条。")
        else:
            print(f"  {k}: {STATUS[g['status']]} | "+json.dumps(g,ensure_ascii=False))
    return 0 if p['status']=='packed' else (3 if p['status']=='impossible' else 4)


def edit(score,pointer,value):
    if not pointer.startswith('/') or pointer=='/':
        raise InputError("编辑路径使用 /kits 或 /parts/0/release 等格式")
    keys=[k.replace('~1','/').replace('~0','~') for k in pointer[1:].split('/')]
    current=score
    def key_for(obj,key):
        if isinstance(obj,list) and key.isdigit() and len(key)<8 and int(key)<len(obj): return int(key)
        if isinstance(obj,dict) and key in obj:return key
        raise InputError("编辑路径不存在："+pointer)
    for key in keys[:-1]:
        current=current[key_for(current,key)]
    current[key_for(current,keys[-1])]=json.loads(value)


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    subs=parser.add_subparsers(dest='command',required=True)
    new=subs.add_parser('new',help='复制可编辑的中文课程样例');new.add_argument('output',type=Path)
    for cmd in ('check','export','set'):
        p=subs.add_parser(cmd,help={'check':'校验并计算','export':'编译一个新的课程包','set':'修改一个 JSON 路径并另存'}[cmd])
        p.add_argument('score',type=Path)
        p.add_argument('--limit',type=int,default=100000,help='每批状态搜索预算，默认 100000')
        if cmd=='export':p.add_argument('directory',type=Path)
        if cmd=='set':
            p.add_argument('pointer');p.add_argument('value');p.add_argument('output',type=Path)
    rp=subs.add_parser('reopen',help='核对归档并重新计算');rp.add_argument('directory',type=Path)
    for cmd in ('trial-sheet','trial-report'):
        p=subs.add_parser(cmd,help='创建独立试卷记录' if cmd=='trial-sheet' else '根据冻结区间审核试卷修短量')
        p.add_argument('directory',type=Path)
        if cmd=='trial-report':p.add_argument('log',type=Path)
        p.add_argument('output',type=Path)
    a=parser.parse_args(argv)
    try:
        if a.command=='new':
            write_new(a.output,read_score(Path(__file__).parent/'examples/tidal-garden.json'))
            print("已保存可编辑项目",a.output);return 0
        if a.command in ('trial-sheet','trial-report'):
            from trials import blank_log,evaluate,report_text
            s,p=reopen(a.directory)
            score_hash=digest(a.directory/'score.json');plan_hash=digest(a.directory/'plan.json')
            if a.command=='trial-sheet':
                write_new(a.output,blank_log(p,score_hash,plan_hash))
                print("已生成待填试卷表，请记录操作者、数据来源、修短量与捏形前实测直径。")
            else:
                result=evaluate(s,p,read_score(a.log),score_hash,plan_hash)
                write_new(a.output,result);print(report_text(result))
            print("已保存",a.output)
            return 0
        if a.command=='reopen':
            s,p=reopen(a.directory)
            return report(s,p)
        if not 1<=a.limit<=2000000:raise InputError('--limit 范围为 1 至 2000000')
        s=read_score(a.score)
        if a.command=='set':edit(s,a.pointer,a.value)
        p=compile_score(s,a.limit)
        if a.command=='set':write_new(a.output,s);print("已另存",a.output)
        if a.command=='export':
            export(a.directory,s,p,a.limit);print("已导出",a.directory)
        return report(s,p)
    except (InputError,OSError,json.JSONDecodeError,UnicodeError,ImportError) as exc:
        print("无法完成：",exc,file=sys.stderr);return 2


if __name__=='__main__':
    sys.exit(main())
