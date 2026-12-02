"""Offline AAC print book compiler. Python 3.10+; no third-party runtime packages."""
import argparse
import base64
import binascii
import csv
import html
import io
import json
import re
import sys
import zipfile
from collections import deque
from contextlib import nullcontext
from pathlib import Path

ROOT = Path(__file__).resolve().parent
LIMIT = 64 * 1024 * 1024
LEGACY_FIELDS = ['label','vocalization','page','board','row','column','presses','route']
FIELDS = LEGACY_FIELDS + ['kind']
E = html.escape

def require(condition, message):
    if not condition:
        raise ValueError(message)

def obj(value, location):
    require(isinstance(value,dict), f'{location} 应为对象')
    return value

def ident(value):
    require(type(value) in (int,str) and str(value) != '', f'无效 ID {value!r}')
    return str(value)

def mapping(entries, location):
    require(isinstance(entries,list), f'{location} 应为数组')
    result = {}
    for entry in entries:
        key = ident(obj(entry,location).get('id'))
        require(key not in result, f'{location} 重复 ID {key}')
        result[key] = entry
    return result

def raster(data):
    # Validate container bounds and opening/closing records before embedding.
    if (data.startswith(b'\x89PNG\r\n\x1a\n') and data[8:16] == b'\x00\x00\x00\rIHDR'
            and len(data) >= 57 and b'IDAT' in data[33:-12]
            and data.endswith(b'\x00\x00\x00\x00IEND\xaeB`\x82')):
        kind = 'png'
    elif (data.startswith((b'GIF87a', b'GIF89a')) and len(data) >= 26
          and data[6:8] != b'\0\0' and data[8:10] != b'\0\0'
          and b'\x2c' in data[13:-1] and data.endswith(b';')):
        kind = 'gif'
    elif data.startswith(b'\xff\xd8\xff') and b'\xff\xda' in data and data.endswith(b'\xff\xd9'):
        kind = 'jpeg'
    else:
        return ''
    return 'data:image/'+kind+';base64,'+base64.b64encode(data).decode()

def media_source(entry, key, image_paths, archive, names):
    raw = entry.get('data')
    if isinstance(raw,str) and raw.startswith('data:image/') and ';base64,' in raw:
        try:
            image = raster(base64.b64decode(''.join(raw.split(',',1)[1].split()),validate=True))
            if image:
                return image
        except (ValueError,binascii.Error):
            pass
    path = entry.get('path') or image_paths.get(key)
    if archive and isinstance(path,str) and path in names:
        return raster(archive.read(path))
    return ''

def color(value):
    value = str(value).strip()
    if re.fullmatch(r'#[0-9a-fA-F]{3}(?:[0-9a-fA-F]{3})?',value):
        h = value[1:]
        if len(h)==3: h = ''.join(c*2 for c in h)
        return '#'+h
    m = re.fullmatch(r'rgba?\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)(?:\s*,\s*(0?(?:\.\d+)?|1(?:\.0+)?))?\s*\)',value)
    if m and all(int(v)<=255 for v in m.groups()[:3]):
        alpha = float(m[4] or 1)
        return '#' + ''.join(f'{round(int(v)*alpha+255*(1-alpha)):02x}' for v in m.groups()[:3])
    return '#faf9f3'

def ink(bg):
    rgb = [int(bg[i:i+2],16)/255 for i in (1,3,5)]
    linear = [v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4 for v in rgb]
    return '#101e18' if sum(a*b for a,b in zip(linear,(.2126,.7152,.0722)))>.21 else '#ffffff'

def read_book(source):
    require(source.stat().st_size <= LIMIT, '文件超过 64 MiB')
    is_zip = zipfile.is_zipfile(source)
    manager = zipfile.ZipFile(source) if is_zip else nullcontext(None)
    notes = []
    with manager as archive:
        names, aliases, image_paths = set(), {}, {}
        if archive:
            members = archive.infolist()
            require(len(members)<=4096 and sum(m.file_size for m in members)<=LIMIT, '归档超过 4096 个成员或解压后 64 MiB')
            names = set(archive.namelist())
            require(len(names)==len(members), '归档含重复路径')
            require('manifest.json' in names, '归档缺少 manifest.json')
            manifest = obj(json.loads(archive.read('manifest.json')), 'manifest')
            root = manifest.get('root')
            require(isinstance(root,str) and root in names, 'manifest.root 找不到根板文件')
            paths = obj(manifest.get('paths',{}),'manifest.paths')
            aliases = obj(paths.get('boards',{}),'paths.boards')
            image_paths = obj(paths.get('images',{}),'paths.images')
            board_paths = {n for n in names if n.lower().endswith('.obf')} | {root}
            for key,path in aliases.items():
                require(isinstance(path,str),'paths.boards 的值应为路径')
                if path in names: board_paths.add(path)
                else: notes.append(('missing_file',key,0,0,path))
            raw = {p:json.loads(archive.read(p)) for p in sorted(board_paths)}
        else:
            root = source.name
            raw = {root:json.loads(source.read_bytes())}
        boards, ids = {}, {}
        for path,b in raw.items():
            obj(b,path)
            require(b.get('format')=='open-board-0.1',f'{path} 仅支持 open-board-0.1')
            key = ident(b.get('id'))
            require(key not in ids,f'板 ID 重复 {key}')
            ids[key] = path
            g = obj(b.get('grid'),f'{path} grid')
            rows,cols,order = g.get('rows'),g.get('columns'),g.get('order')
            require(all(type(v) is int and 1<=v<=20 for v in (rows,cols)),f'{path} 行列应在 1..20')
            require(isinstance(order,list) and len(order)==rows and all(isinstance(r,list) and len(r)==cols for r in order),f'{path} grid.order 与行列数不符')
            buttons = mapping(b.get('buttons'),f'{path} buttons')
            images = mapping(b.get('images',[]),f'{path} images')
            cells = []
            for i,row in enumerate(order,1):
                for j,btn_id in enumerate(row,1):
                    cell = {'row':i,'col':j,'kind':'empty'}
                    cells.append(cell)
                    if btn_id is None: continue
                    btn = buttons.get(ident(btn_id))
                    if btn is None:
                        notes.append(('missing_button',key,i,j,str(btn_id)))
                        continue
                    if btn.get('hidden') is True: continue
                    label,voice = btn.get('label') or '',btn.get('vocalization') or ''
                    require(isinstance(label,str) and isinstance(voice,str),f'{path} 键文字应为字符串')
                    cell.update(kind='word', label=label or voice or '名称待核实',voice=voice,
                                bg=color(btn.get('background_color')),image='',link=btn.get('load_board'))
                    if not label and not voice: notes.append(('unnamed',key,i,j,str(btn_id)))
                    if btn.get('action') or btn.get('actions'): notes.append(('device_action',key,i,j,str(btn_id)))
                    if btn.get('image_id') is not None:
                        media = ident(btn['image_id'])
                        cell['image'] = media_source(images.get(media,{}),media,image_paths,archive,names)
                        if not cell['image']: notes.append(('missing_image',key,i,j,media))
            name = b.get('name') or key
            require(isinstance(name,str),f'{path} 板名应为字符串')
            boards[path] = dict(key=key,name=name,rows=rows,cols=cols,cells=cells)
        for path,b in boards.items():
            for c in b['cells']:
                if c.get('link') is None: continue
                link = obj(c['link'],f'{path} load_board')
                by_path = link.get('path')
                target_id = str(link.get('id',''))
                by_id = aliases.get(target_id,ids.get(target_id))
                if by_path in boards and by_id in boards and by_path!=by_id:
                    notes.append(('conflicting_link',b['key'],c['row'],c['col'],f'{by_path} / {by_id}'))
                    c['kind']='broken'
                    continue
                dst = by_path if by_path in boards else by_id
                if dst in boards: c.update(kind='link',dst=dst)
                else:
                    c['kind']='broken'
                    notes.append(('missing_link',b['key'],c['row'],c['col'],str(by_path or target_id or link.get('url','?'))))
    return boards, root, notes

def analyze(source):
    boards,root,notes = read_book(source)
    pages, paths = {root:1}, {root:[]}
    todo = deque([root])
    words = []
    while todo:
        p = todo.popleft()
        board = boards[p]
        for c in board['cells']:
            if c['kind']=='empty': continue
            step = f"第 {pages[p]:02d} 页 第 {c['row']} 行第 {c['col']} 列 {c['label']}"
            seq = paths[p]+[step]
            words.append(dict(label=c['label'],vocalization=c['voice'],page=pages[p],board=board['name'],
                              row=c['row'],column=c['col'],presses=len(seq),kind=c['kind'],route=' → '.join(seq)))
            if c['kind']=='link' and c['dst'] not in pages:
                dst = c['dst']; pages[dst]=len(pages)+1; paths[dst]=seq; todo.append(dst)
    for p in sorted(boards.keys()-pages.keys()):
        notes.append(('unreachable',boards[p]['key'],0,0,p))
    # A DFS back edge identifies a cycle; converging branches alone do not.
    state = {root:'visiting'}
    stack = [(root,iter(boards[root]['cells']))]
    while stack:
        p,cells = stack[-1]
        c = next(cells,None)
        if c is None:
            state[p]='done'; stack.pop(); continue
        if c['kind']!='link': continue
        dst = c['dst']
        if state.get(dst)=='visiting':
            notes.append(('cycle',boards[p]['key'],c['row'],c['col'],boards[dst]['key']))
        elif dst not in state:
            state[dst]='visiting'; stack.append((dst,iter(boards[dst]['cells'])))
    return boards,pages,words,notes

def tsv(rows,fields):
    out = io.StringIO()
    writer = csv.DictWriter(out,fields,delimiter='\t',lineterminator='\n')
    writer.writeheader(); writer.writerows(rows)
    return out.getvalue()

def route_label(word):
    suffix = '（目标页缺失）' if word.get('kind') == 'broken' else ''
    return word['route'] + suffix

def render(boards,pages,words):
    sections = []
    for path,n in pages.items():
        b = boards[path]
        cells = []
        for c in b['cells']:
            r,k = c['row'],c['col']
            attrs = f'class="cell {c["kind"]}" id="key-{n}-{r}-{k}"'
            if c['kind']!='link': attrs += ' tabindex="-1"' 
            if c['kind']=='empty':
                cells.append(f'<div {attrs} aria-label="空格"></div>'); continue
            bg = c['bg']; attrs += f' style="--bg:{bg};--ink:{ink(bg)}"'
            dest = pages[c['dst']] if c['kind']=='link' else None
            symbol = f'<img alt="" src="{c["image"]}">' if c['image'] else ''
            label = f'<strong>{E(c["label"])}</strong>'
            if dest:
                cells.append(f'<a {attrs} href="#page-{dest}">{symbol}{label}<small>↗ 第 {dest} 页</small></a>')
            else:
                flag = '<small>目标页缺失</small>' if c['kind']=='broken' else ''
                cells.append(f'<div {attrs}>{symbol}{label}{flag}</div>')
        sections.append(f'''<section id="page-{n}" class="sheet" tabindex="-1">
<header><div><p class="folio">第 {n:02d} 页 / 共 {len(pages):02d} 页</p><h2>{E(b["name"])}</h2></div><span class="dims">{b["rows"]} 行 × {b["cols"]} 列</span></header>
<div class="pan"><div class="grid" style="--rows:{b["rows"]};--cols:{b["cols"]}">{''.join(cells)}</div></div>
<footer><span>↗ 按标记翻页</span><span>沟通册 · {n:02d}</span></footer></section>''')
    options=''.join(f'<option value="page-{n}">{n:02d}　{E(boards[p]["name"])}</option>' for p,n in pages.items())
    results=''.join(f'<li><a href="#key-{w["page"]}-{w["row"]}-{w["column"]}" data-term="{E(w["label"]+" "+w["vocalization"])}"><b>{E(w["label"])}</b>　{E(w["board"])} · 第 {w["page"]} 页<span>{E(route_label(w))}</span></a></li>' for w in words)
    parts = {'BOOK': ''.join(sections), 'OPTIONS': options, 'WORDS': results}
    return re.sub(r'@@(BOOK|OPTIONS|WORDS)@@', lambda match: parts[match[1]], (ROOT/'template.html').read_text())

def render_index(root_name, words):
    entries = []
    for w in sorted(words, key=lambda w: (w['label'].casefold(), w['presses'], w['page'], w['row'], w['column'])):
        voice = f' · {E(w["vocalization"])}' if w['vocalization'] else ''
        warning = '<p class="warning">目标页缺失</p>' if w['kind']=='broken' else ''
        entries.append(f'<article><h2>{E(w["label"])}</h2><p class="origin">{E(w["board"])}'
                       f' · {w["presses"]} 次按键{voice}</p><p>{E(w["route"])}</p>{warning}</article>')
    parts = {'NAME': E(root_name), 'COUNT':str(len(words)), 'ENTRIES':''.join(entries)}
    template=(ROOT/'index-template.html').read_text()
    return re.sub(r'@@(NAME|COUNT|ENTRIES)@@', lambda m: parts[m[1]], template)

def main():
    p = argparse.ArgumentParser(description='离线沟通板纸册与词汇路径')
    group = p.add_subparsers(dest='cmd',required=True)
    build = group.add_parser('build'); build.add_argument('input',type=Path); build.add_argument('output',type=Path)
    find = group.add_parser('find'); find.add_argument('index',type=Path); find.add_argument('term')
    args = p.parse_args()
    if args.cmd=='find':
        term=args.term.strip().casefold()
        require(term,'搜索词不能为空')
        with args.index.open(encoding='utf-8',newline='') as f:
            reader=csv.DictReader(f,delimiter='\t')
            require(reader.fieldnames in (FIELDS, LEGACY_FIELDS),'词汇表列名不符')
            matches=[w for w in reader if any(term in w[k].casefold() for k in ('label','vocalization'))]
        for w in matches: print(route_label(w))
        print(f'{len(matches)} 条路径'); return
    boards,pages,words,notes = analyze(args.input)
    keys=['type','board_id','row','column','detail']
    outputs={'book.html':render(boards,pages,words),'index.tsv':tsv(words,FIELDS),
             'word-index.html':render_index(boards[next(iter(pages))]['name'],words),
             'audit.tsv':tsv([dict(zip(keys,n)) for n in notes],keys)}
    args.output.mkdir(parents=True,exist_ok=True)
    for name,content in outputs.items(): (args.output/name).write_text(content,encoding='utf-8')
    print(f'{len(pages)} 张可达板 / {len(boards)} 张源板 · {len(words)} 个可见键 · {len(notes)} 条诊断')

if __name__=='__main__':
    try: main()
    except (OSError,ValueError,TypeError,KeyError,zipfile.BadZipFile,RuntimeError) as err:
        sys.exit(f'board-route: {err}')
