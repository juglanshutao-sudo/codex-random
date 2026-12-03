"""Build the batch gallery and an offline reader beside it.

    python3 _lab/batches/20261202-bd335369/build_gallery.py . [preview/index.html]

Run after project statuses, review indexes and report.md are finalized.
Preview mode tolerates documents that are still being written.
"""
import argparse
import base64
from concurrent.futures import ThreadPoolExecutor
from html import escape
import json
import mimetypes
import os
from pathlib import Path
import posixpath
import re
import subprocess
from urllib.parse import quote, unquote, urlsplit, urlunsplit
import zipfile

from lxml import html as dom

BATCH = "20261202-bd335369"
UPSTREAM = "https://github.com/juglanshutao-sudo/codex-random"
CATEGORIES = {"F":"研究实验", "C":"实用软件", "B":"可玩作品", "A":"艺术与创作", "G":"基础系统"}
ORDER = (9,3,8,10,11,12,1,2,4,5,6,7,13,14,15,16)
COVERS = {
    "P01":"coordinates/coordinates.svg", "P03":"evidence/five-terminals.svg",
    "P08":"evidence/palomar-profile.png", "P09":"evidence/v3/desktop.png",
    "P10":"evidence/v3/desktop-cue.png", "P11":"evidence/v3/desktop-hands.png",
    "P12":"evidence/v3/study-1280.png",
}

def h(value):
    return escape(str(value), quote=True)

def rel(path, parent):
    return quote(os.path.relpath(path, parent).replace(os.sep, "/"), safe="/")

def main():
    args=argparse.ArgumentParser(description=__doc__)
    args.add_argument("repo", type=Path)
    args.add_argument("preview", type=Path, nargs="?")
    opts=args.parse_args()
    root=opts.repo.resolve()
    batch=root/"_lab"/"batches"/BATCH
    out=opts.preview.resolve() if opts.preview else batch/"index.html"
    out.parent.mkdir(parents=True,exist_ok=True)
    reader=out.with_name("reader.html")
    if reader==out:
        raise ValueError("Choose a gallery filename other than reader.html")
    proposals=json.loads((batch/"selection.json").read_text())["proposals"]
    projects={p["slot"]:(root/p["project_path"]) for p in proposals}
    metas={slot:json.loads((folder/"project.json").read_text()) for slot,folder in projects.items()}
    roots=[batch,*projects.values()]
    docs={p for directory in roots for p in directory.rglob("*.md") if p.is_file()}
    titles={}
    demos={}
    for slot,project in projects.items():
        target=project/metas[slot]["demo"]
        if not target.is_file():
            raise FileNotFoundError(target)
        if target.suffix.lower() in {".docx",".txt",".geojson",".json",".csv",".tsv"}:
            docs.add(target)
            titles[target]=metas[slot]["title"]+" · 演示"
        demos[slot]=target
    def doclink(path):
        return rel(reader,out.parent)+"?doc="+quote(path.relative_to(root).as_posix(),safe="/")
    def local_link(path):
        if path.is_dir() and (path/"README.md").is_file():
            path=path/"README.md"
        if path==batch/"index.html" or (path==batch/"gallery.md" and path not in docs):
            return rel(out,out.parent)
        return doclink(path) if path in docs else rel(path,out.parent)

    def rewrite(url, src):
        bits=urlsplit(url)
        if not bits.path or bits.scheme in ("data","mailto","tel"):
            return url
        if bits.scheme or bits.netloc:
            # Localize links to bundled files on the named current branches.
            # Keep citations to fixed commits and third-party sources intact.
            match=re.fullmatch(r"/juglanshutao-sudo/codex-random/(?:blob|tree)/(?:main|batch/"+re.escape(BATCH)+r")/(.+)",unquote(bits.path))
            if bits.hostname!="github.com" or not match:
                return url
            target=Path(os.path.normpath(root/match.group(1)))
            if not target.exists() or not any(target.is_relative_to(d) for d in roots):
                return url
        else:
            target=Path(os.path.normpath(src.parent/unquote(bits.path)))
            if not any(target.is_relative_to(d) for d in roots):
                if target.is_relative_to(root):
                    return UPSTREAM+"/blob/main/"+quote(target.relative_to(root).as_posix(),safe="/")+("#"+bits.fragment if bits.fragment else "")
                return url
        if not target.exists() and target not in (batch/"gallery.md",batch/"index.html") and not opts.preview:
            raise FileNotFoundError(f"{src.relative_to(root)} links to missing {target}")
        dest=urlsplit(local_link(target))
        query=dest.query if not bits.query else "&".join(q for q in (dest.query,bits.query) if q)
        return urlunsplit((dest.scheme,dest.netloc,dest.path,query,bits.fragment))

    def render(src):
        key=src.relative_to(root).as_posix()
        if src.suffix.lower() in (".md",".docx"):
            fmt="gfm+tex_math_dollars" if src.suffix.lower()==".md" else "docx"
            result=subprocess.run(["pandoc","--from",fmt,"--to","html5","--mathml","--wrap=none",str(src)],check=True,stdout=subprocess.PIPE)
            body=dom.fragment_fromstring(result.stdout.decode("utf-8"),create_parent="div")
            if src.suffix.lower()==".docx":
                with zipfile.ZipFile(src) as z:
                    for img in body.xpath(".//img[@src]"):
                        name=img.get("src")
                        if not urlsplit(name).scheme and "word/"+name in z.namelist():
                            mime=mimetypes.guess_type(name)[0] or "application/octet-stream"
                            img.set("src","data:"+mime+";base64,"+base64.b64encode(z.read("word/"+name)).decode("ascii"))
            for node in body.iterdescendants():
                for attr in ("href","src","poster"):
                    if attr in node.attrib:
                        node.set(attr,rewrite(node.get(attr),src))
            heading=body.find("h1")
            title=titles.get(src) or (heading.text_content().strip() if heading is not None else src.stem)
            markup=dom.tostring(body,encoding="unicode",method="html")
            if heading is None:
                markup="<h1>"+h(title)+"</h1>"+markup
        else:
            title=titles[src]
            markup=f"<h1>{h(title)}</h1><pre>{h(src.read_text(encoding='utf-8'))}</pre>"
        return f'<template data-doc="{h(key)}" data-title="{h(title)}" data-original="{h(rel(src,out.parent))}">{markup}</template>'

    def review_path(project,meta):
        candidate=project/(meta.get("review") or "reviews/README.md")
        if candidate.is_dir():
            candidate=candidate/"README.md"
        if candidate.is_file():
            return candidate
        if opts.preview:
            return next(iter(sorted((project/"reviews").glob("*-final.md"))),project/"README.md")
        raise FileNotFoundError(candidate)

    groups=[]
    cards=[]
    for n in ORDER:
        slot=f"P{n:02}";p=projects[slot];meta=metas[slot]
        cat=CATEGORIES[meta["category"]];groups.append(cat)
        demo=demos[slot];entry=p/"index.html" if (p/"index.html").is_file() else demo
        entry_link=local_link(entry)
        cover=p/COVERS[slot] if slot in COVERS else None
        if cover and not cover.is_file():
            raise FileNotFoundError(cover)
        img=f'<a class="image" href="{h(entry_link)}" aria-label="打开{h(meta["title"])}"><img loading="lazy" src="{h(rel(cover,out.parent))}" alt="{h(meta["title"])}的作品或实测图"></a>' if cover else ""
        label="开始体验" if entry.suffix.lower()==".html" else "查看演示"
        secondary=f'<a href="{h(local_link(demo))}">示例棋谱</a>' if slot=="P09" and entry!=demo else ""
        cards.append(f'''<article data-group="{h(cat)}">{img}<div class="item"><p class="kind">{slot} · {h(cat)} · {h(meta["status"])}</p><h2>{h(meta["title"])}</h2><p class="summary">{h(meta.get("core_mechanism") or meta["summary"])}</p><nav><a href="{h(entry_link)}">{label}</a>{secondary}<a href="{h(local_link(p/"README.md"))}">项目说明</a><a href="{h(local_link(review_path(p,meta)))}">独立评审</a></nav><details><summary>在项目目录中运行</summary><code>{h(meta["run"])}</code></details></div></article>''')
    report=batch/"report.md"
    if not report.is_file():
        if not opts.preview:
            raise FileNotFoundError(report)
        report=batch/"startup.md"
    controls="".join(f'<button type="button" aria-pressed="{str(k=="全部").lower()}">{h(k)}</button>' for k in ["全部",*dict.fromkeys(groups)])
    doc_list=sorted(docs)
    with ThreadPoolExecutor(max_workers=4) as ex:
        templates="\n".join(ex.map(render,doc_list))
    status=f'''<footer><a href="{h(local_link(report))}">查看版本与审查报告</a> · <a href="{UPSTREAM}">在线代码仓库</a></footer>'''
    gallery=f'''<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>自主研发实验室 · {BATCH}</title><style>{CSS}</style></head><body><header><p>自主研发实验室 · {BATCH}</p><h1>本批作品</h1></header><main><div id="filters" role="group" aria-label="按类别筛选">{controls}</div><div class="grid">{"".join(cards)}</div></main>{status}<script>{FILTER}</script></body></html>'''
    reading=f'''<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>本批文档 · {BATCH}</title><style>{READER_CSS}</style></head><body><header><a href="{h(rel(out,out.parent))}">← 本批作品</a><a id="original" hidden>原始文件</a></header><main id="content"></main>{templates}<script>{READER_JS}</script></body></html>'''
    reader.write_text(reading+"\n",encoding="utf-8")
    out.write_text(gallery+"\n",encoding="utf-8")
    print(f'{len(cards)} projects; {len(docs)} local documents; {out} and {reader}')

FILTER="""const buttons=[...document.querySelectorAll('#filters button')];
for(const button of buttons)button.addEventListener('click',()=>{
  for(const b of buttons)b.setAttribute('aria-pressed',String(b===button));
  for(const a of document.querySelectorAll('article'))a.hidden=button.textContent!=='全部'&&a.dataset.group!==button.textContent;
});"""

READER_JS="""const key=new URLSearchParams(location.search).get('doc');
const docs=[...document.querySelectorAll('template[data-doc]')];
const page=docs.find(t=>t.dataset.doc===key);
const content=document.getElementById('content');
if(page){
  document.title=page.dataset.title+' · 本批文档';
  content.replaceChildren(page.content.cloneNode(true));
  const source=document.getElementById('original');
  source.href=page.dataset.original;source.hidden=false;
  if(location.hash){try{document.getElementById(decodeURIComponent(location.hash.slice(1)))?.scrollIntoView()}catch{}}
}else{
  const heading=document.createElement('h1');heading.textContent='本批文档';content.append(heading);
  const list=document.createElement('ul');content.append(list);
  for(const doc of docs){
    const row=document.createElement('li'),link=document.createElement('a');
    link.href='?doc='+encodeURIComponent(doc.dataset.doc);link.textContent=doc.dataset.doc;row.append(link);list.append(row);
  }
}"""
READER_CSS="""*{box-sizing:border-box}html{color-scheme:light}body{margin:0;background:#f7f5ef;color:#24332d;font:16px/1.8 'Source Sans 3','Noto Sans CJK SC',system-ui,sans-serif}
header,main{width:min(96%,54rem);margin:auto;padding:1rem clamp(.45rem,3vw,2rem)}header{display:flex;justify-content:space-between;border-bottom:1px solid #b7c2b9}main{padding-bottom:4rem;overflow-wrap:anywhere}a{color:#18553e;text-underline-offset:.2em}a:focus-visible{outline:3px solid #a34d11}
h1,h2,h3{line-height:1.35;color:#20372e}h1{font-family:serif;font-size:clamp(1.9rem,5vw,3rem)}h2{margin-top:1.8em}img,svg{max-width:100%;height:auto!important}pre{font-size:.9rem;background:#edece4;padding:1rem;overflow:auto;line-height:1.5}code{font-family:ui-monospace,monospace}blockquote{margin-left:0;padding-left:1em;border-left:3px solid #909c91}table{display:block;max-width:100%;overflow:auto;border-collapse:collapse;font-size:.94rem}td,th{padding:.4rem .65rem;border:1px solid #bfcac2;text-align:left}th{background:#e2e9e4}math{max-width:100%;overflow-x:auto}figure{margin:1em 0}figcaption{font-size:.9rem;color:#45584e}[hidden]{display:none!important}"""

CSS = "*{box-sizing:border-box}html{color-scheme:light}body{margin:0;background:#f5f3ed;color:#202d2b;font:16px/1.6 'Source Sans 3','Noto Sans CJK SC',system-ui,sans-serif}header,main,footer{max-width:1260px;margin:auto;padding-inline:clamp(18px,4vw,56px)}header{padding-top:clamp(42px,8vw,90px);padding-bottom:25px}h1,h2,p{margin:0}h1{font:600 clamp(32px,5.8vw,78px)/1.15 'Noto Serif CJK SC',serif;letter-spacing:-.04em}header p,.kind{font-size:13px;color:#496059;margin-bottom:10px}#filters{display:flex;gap:7px;flex-wrap:wrap;border-block:1px solid #b7c2b9;padding:14px 0;margin-bottom:22px}button{background:transparent;color:#234239;border:1px solid #7f9288;border-radius:99px;padding:8px 15px;font:inherit;font-size:14px;cursor:pointer}button[aria-pressed=true]{background:#24483e;color:white}button:focus-visible,a:focus-visible,summary:focus-visible{outline:3px solid #a34d11;outline-offset:4px}.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,315px),1fr));gap:24px}.grid article{align-self:start;border-block-start:3px solid #32564a;background:#fffdfa;overflow:hidden}.item{padding:22px}.kind{letter-spacing:.03em}h2{font:600 24px/1.4 'Noto Serif CJK SC',serif;margin-bottom:10px}.summary{font-size:15px;color:#344b44}.image{display:block;background:white}.image img{display:block;width:100%;height:180px;object-fit:contain}nav{display:flex;flex-wrap:wrap;gap:14px;margin:16px 0 4px}a{color:#1b5943;text-underline-offset:.25em}details{margin-top:15px;border-top:1px solid #dadfd7;padding-top:9px;font-size:13px}summary{cursor:pointer}code{white-space:pre-wrap;overflow-wrap:anywhere}footer{padding-block:36px;color:#465950;font-size:14px}[hidden]{display:none!important}@media(prefers-reduced-motion:reduce){*{scroll-behavior:auto}}"

if __name__=="__main__":
    main()
