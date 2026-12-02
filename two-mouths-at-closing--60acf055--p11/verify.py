"""Check released PDFs and replay independently projected actor parts."""
import argparse
import re
from pathlib import Path
import fitz
from rehearsal import ROOT, compile_score, load, part
from pickup import after_join

EVENT = re.compile(r'^(\d+) \+(\d+)\s+(A|B|AB)\s+(.+)$')


def timeline(file, beats):
    ticks = {}
    for row in file.read_text().splitlines():
        m = EVENT.match(row)
        if not m:
            continue
        beat, length = int(m[1]), int(m[2])
        for t in range(beat, beat+length):
            assert t not in ticks, (file,t)
            ticks[t] = (beat,length,m[4])
    assert set(ticks) == set(range(1,beats+1)), file
    return ticks


def check_book(book, base, images=None):
    for variant, version in ((False,"standard"),(True,"variation")):
        folder = base / version
        blocks = compile_score(book,variant)
        total = blocks[-1].end-1
        actors = [timeline(folder/f"{role}.txt",total) for role in ("A","B")]
        assert len((folder/"beats.txt").read_text().splitlines()) > total
        print(f"\n{version} · 机器按分谱走读；每行是一个新的入声、休止或听令，非真人演出。")
        print("拍   店                                  | 客")
        for t in range(1,total+1):
            ae,be = [actor[t] for actor in actors]
            if t not in (ae[0],be[0]):
                continue
            for left,right in ((ae,be),(be,ae)):
                if left[0]==t and left[2].startswith("发令 "):
                    assert right[:2] == left[:2] and right[2] == left[2].replace("发令","听令",1), (version,t)
                if left[2].startswith(("齐读","〔一起吸气〕")):
                    assert ae == be, (version,t,ae,be)
            lines = [event[2] if event[0]==t else "（承前）" for event in (ae,be)]
            print(f"{t:03}  {lines[0]} | {lines[1]}")
        # Master carries each shared utterance once. Parts each have a copy.
        interleaved = (folder/"interleaved.txt").read_text()
        parallel = (folder/"parallel.txt").read_text()
        assert interleaved.count("齐读 ") == parallel.count("齐读 ") == len(blocks)
        for role, pages in (("full",3),("A",1),("B",1)):
            with fitz.open(folder/f"{role}.pdf") as doc:
                assert len(doc)==pages
                for i,page in enumerate(doc,1):
                    assert abs(page.rect.width-595.276)<.02 and abs(page.rect.height-841.89)<.02
                    text = page.get_text().replace(" ","").replace("\n","")
                    for phrase in ("走丢就说「停」","店报会合号","客复报同号"):
                        assert phrase in text, (version,role,i,phrase)
                    expected = [b for b in blocks if role!="full" or b.scene==i]
                    for b in expected:
                        for e in (b.events if role=="full" else part(b,role)):
                            if e.text:
                                assert e.text in text, (version,role,i,e.text)
                        assert b.anchor["call"] in text
                    pixmap = page.get_pixmap(matrix=fitz.Matrix(1.5,1.5),alpha=False)
                    # A rendered title occupies this known ink area. Broken CFF
                    # CID mapping can give perfect get_text() but a blank title.
                    top = page.get_pixmap(matrix=fitz.Matrix(1,1), colorspace=fitz.csGRAY,
                            clip=fitz.Rect(36,85,210,140) if role=="full" else fitz.Rect(36,67,255,107))
                    assert sum(p<155 for p in top.samples)>450, (version,role,i,"title lacks ink")
                    if images:
                        images.mkdir(parents=True,exist_ok=True)
                        pixmap.save(images/f"{version}-{role}-{i}.png")
        with fitz.open(folder/"practice.pdf") as doc:
            assert len(doc)==1
            page=doc[0]
            assert abs(page.rect.width-595.276)<.02 and abs(page.rect.height-841.89)<.02
            text=page.get_text().replace(" ","").replace("\n","")
            for block in blocks:
                call,breath,shared=block.events[-3:]
                assert call.text in text and f"核对会合{block.anchor['id']}" in text
                assert f'{breath.beat:03}吸一拍{shared.beat:03}齐读{shared.text}{shared.n}拍' in text
                listener="B" if call.role=="A" else "A"
                nxt=after_join(blocks,block,listener)
                if nxt:
                    phrase=nxt.text if nxt.kind=="say" else "休"
                    assert f'{nxt.beat:03}{phrase}{nxt.n}拍' in text, (version,block.anchor)
                else:
                    assert "全剧收声。" in text
            if images:
                page.get_pixmap(matrix=fitz.Matrix(1.5,1.5),alpha=False).save(images/f"{version}-practice-1.png")
        print(f"结束。两份独立分谱各 {total} 拍；{len(blocks)} 次发令、吸气、齐读一致。总谱 3 页，分谱各 1 页，全部 A4。")


if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--score", type=Path, default=ROOT/"score.json")
    p.add_argument("--edition", type=Path, default=ROOT/"edition")
    p.add_argument("--images", type=Path)
    a=p.parse_args()
    check_book(load(a.score),a.edition,a.images)
