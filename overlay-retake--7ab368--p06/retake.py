#!/usr/bin/env python3
"""Generate a revised EPUB draft, pickup sheet and auditable migration report."""
import argparse
import csv
import hashlib
import json
import sys
import tempfile
from bisect import bisect_left
from collections import Counter, defaultdict
from pathlib import Path
from zipfile import BadZipFile

from lxml.etree import XMLSyntaxError
from book import Book, add_overlays, require


def group(lines):
    groups = defaultdict(list)
    for i, seg in enumerate(lines):
        groups[seg.text].append(i)
    return groups


def align(chapter, old, new):
    before, after = group(old), group(new)
    pairs = [(j,before[s.text][0]) for j,s in enumerate(new) if len(before[s.text])==len(after[s.text])==1]
    # An anchor must agree with every other unique pair, in both directions.
    prefix = []
    high = -1
    for _,i in pairs:
        prefix.append(high)
        high = max(i,high)
    low = len(old)
    anchors = {}
    for (j,i), high in reversed(list(zip(pairs,prefix))):
        if high < i < low and old[i].role==new[j].role and not (old[i].sensitive or new[j].sensitive):
            anchors[j]=i
        low = min(i,low)
    stops = [-1,*sorted(anchors),len(new)]
    bounds = {-1:-1,**anchors,len(new):len(old)}
    rows = []
    for j,s in enumerate(new):
        p = bisect_left(stops,j)
        left = stops[p-1]
        right = stops[p] if j not in anchors else stops[p+1]
        a,b = bounds[left],bounds[right]
        all_hits = before[s.text]
        near = [i for i in all_hits if a<i<b]
        action,why = "REVIEW","同句的上下文不能唯一定位录音"
        if j in anchors:
            candidates=[anchors[j]]
            action,why="REUSE","唯一同文、语言角色一致、顺序一致"
        elif all_hits:
            candidates = near or all_hits
            if any(old[i].sensitive or old[i].role!=s.role for i in candidates) or s.sensitive:
                why="发音标记、语言或结构角色需复听"
            elif len(near)==1 and len([jj for jj in after[s.text] if left<jj<right])==1 and len(all_hits)>1:
                matches_in_gap = [(jj,ii) for jj in range(left+1,right) for ii in before[new[jj].text] if a<ii<b]
                if all((jj-j)*(ii-near[0]) >= 0 for jj,ii in matches_in_gap):
                    action,why="REUSE","前后确定锚点之间仅有一个同文候选，顺序一致"
                else:
                    why="上下文内存在交叉顺序"
            elif not near or len(all_hits)==len(after[s.text])==1:
                why="同文在旧新版中的顺序不一致"
        else:
            candidates=list(range(a+1,b))
            if s.sensitive:
                why="发音内容需人工确认"
            elif len(candidates)==1 and right-left>2:
                why="一个旧时段对应多个新版片段，需要复听并标出切点"
            elif len(candidates)>1 and right-left==2:
                why="多个旧时段可能对应新版一段，需要检查其读序与边界"
            else:
                action="RECORD"
                why="正文有改动，旧录音不能直接使用" if candidates else "新版新增，缺少对应旧时段"
        rows.append({"chapter":chapter,"target":s.key,"text":s.text,"action":action,"reason":why,
                     "candidates":[{"source":old[i].key,"text":old[i].text,"clips":old[i].clips} for i in candidates],
                     "clips":old[candidates[0]].clips if action=="REUSE" else []})
    return rows


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8")) if path else {}


def migrate(old_path, new_path, out, mapping=None, decisions=None, foliate=False):
    old, new = Book(old_path,True), Book(new_path,False)
    manual = read_json(mapping)
    require(isinstance(manual,dict) and set(manual)<=set(new.chapters) and all(isinstance(s,str) and s in old.chapters for s in manual.values()), "章节映射格式为新版 XHTML 路径到旧版 XHTML 路径")
    counts = Counter(new.titles.values())
    links = {}
    for target,title in new.titles.items():
        possible = [p for p,t in old.titles.items() if title and t==title]
        if target in manual:
            links[target] = manual[target]
        elif len(possible)==1 and counts[title]==1 and possible[0] not in manual.values():
            links[target] = possible[0]
    require(len(set(links.values()))==len(links), "同一旧章不可分配两次")
    rows = []
    for chapter, segments in new.chapters.items():
        mapped = links.get(chapter)
        items=align(chapter,old.chapters.get(mapped,[]),segments)
        if mapped is None:
            for r in items:
                r.update(action="REVIEW",reason="章节对应未确定，可提交章节映射重跑")
        rows.extend(items)
    for row in rows:
        row["source"] = row["candidates"][0]["source"] if row["action"] == "REUSE" else None
    fingerprints = dict(old_sha256=digest(old_path),new_sha256=digest(new_path))
    if decisions:
        from decisions import apply
        apply(old, rows, Path(decisions), fingerprints)
    out=Path(out)
    require(not out.exists(), f"输出目录已存在 {out}；请指定新目录")
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as temp:
        work=Path(temp)/"bundle"
        work.mkdir()
        excerpts = None
        if foliate:
            from physical_audio import prepare
            excerpts = prepare(old, new, rows, Path(temp))
        duration=add_overlays(old,new,rows,work/"draft.epub",excerpts)
        accepted={r["source"] for r in rows if r["action"]=="REUSE"}
        voiced = [r for r in rows if r["action"] in ("REUSE","RECORDED")]
        if voiced:
            reopened = Book(work/"draft.epub", True)
            if excerpts:
                removed_hashes = {
                    hashlib.sha256(old.files[r["clips"][0]["audio"]]).digest()
                    for r in voiced if r["target"] in excerpts
                }
                require(not any(hashlib.sha256(data).digest() in removed_hashes
                                for data in reopened.files.values()), "兼容包仍含应隔离的来源媒体")
            exported = [seg for chapter in reopened.chapters.values() for seg in chapter]
            require([seg.key for seg in exported] == [r["target"] for r in voiced], "重开后 SMIL 锚点或顺序不符")
            for seg, row in zip(exported, voiced):
                clip, requested = seg.clips[0], row["clips"][0]
                placement = row.get("export_clip", requested)
                excerpt = excerpts.get(row["target"]) if excerpts is not None else None
                expected = excerpt.path.read_bytes() if excerpt else old.files[requested["audio"]]
                require(reopened.files[clip["audio"]] == expected and
                        all(clip[k] == placement[k] for k in ("begin","end")), "重开音频或裁切不符")
        from book import clock
        reuse_duration = sum((clock(r["clips"][0]["end"])-clock(r["clips"][0]["begin"])
                              for r in rows if r["action"]=="REUSE"), 0)
        (work/"decisions-template.json").write_text(json.dumps({**fingerprints,"decisions":[]}, indent=2)+"\n")
        unused=[{"source":s.key,"text":s.text,"clips":s.clips} for segs in old.chapters.values() for s in segs if s.key not in accepted]
        report={"format":1,**fingerprints,"chapters":links,
                "counts":dict(Counter(r["action"] for r in rows)),"reused_seconds":str(reuse_duration),"voiced_seconds":duration,"unvoiced_count":len(rows)-len(voiced),"segments":rows,"unused_old":unused}
        if foliate:
            report["audio_export"]="foliate-clips"
        (work/"report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
        with (work/"pickup.csv").open("w",newline="",encoding="utf-8-sig") as f:
            writer=csv.writer(f)
            writer.writerow(["action","new_anchor","new_text","reason","old_anchor","old_text","audio","clip_begin","clip_end","chosen_source","used_audio","used_begin","used_end"])
            for r in rows:
                for c in r["candidates"] or [{"source":"","text":"","clips":[{}]}]:
                    for clip in c["clips"]:
                        writer.writerow([r["action"],r["target"],r["text"],r["reason"],c["source"],c["text"],clip.get("audio",""),clip.get("begin",""),clip.get("end",""),r.get("source") or "",*((r["clips"] or [{}])[0].get(k,"") for k in ("audio","begin","end"))])
        work.rename(out)
    return report


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("old",help="旧有声 EPUB")
    p.add_argument("new",help="新版文字 EPUB")
    p.add_argument("output",help="新的交付目录")
    p.add_argument("--chapters",help="新版 → 旧版 EPUB 内 XHTML 路径 JSON")
    p.add_argument("--decisions",help="绑定两版指纹的复听裁决或实录时段 JSON")
    p.add_argument("--foliate-clips", action="store_true", help="为 Foliate 物理隔离不连续音轨，需 FFmpeg 和 ffprobe")
    args=p.parse_args()
    try:
        r=migrate(args.old,args.new,args.output,args.chapters,args.decisions,args.foliate_clips)
    except (ValueError,KeyError,BadZipFile,XMLSyntaxError,OSError,AttributeError,TypeError,RuntimeError) as e:
        p.exit(2,f"有声书补录单：{e}\n")
    print(json.dumps({"counts":r["counts"],"reused_seconds":r["reused_seconds"],"output":args.output},ensure_ascii=False))

if __name__=="__main__":
    main()

