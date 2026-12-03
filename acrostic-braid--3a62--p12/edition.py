"""Typeset a reader's letter and its separately shareable author proof."""
import json
import math
from pathlib import Path
from tempfile import TemporaryDirectory

from braid import DraftError, letters

PAPER=(.974,.957,.908)
INK=(.11,.19,.20)
MUTED=(.32,.39,.38)
RUST=(.62,.25,.15)
LINE=(.72,.72,.65)
W,H=500,676


def export(d,proof,destination,text_only=False,comparison=None):
    if destination.exists():
        raise DraftError("导出目录已存在，请指定新目录")
    with TemporaryDirectory(dir=destination.parent) as tmp:
        stage=Path(tmp)/"edition"
        stage.mkdir()
        draft=dict(d,chosen=[r["id"] for r in proof["lines"]])
        def write(name,value):
            (stage/name).write_text(json.dumps(value,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
        write("draft.json",draft)
        write("proof.json",proof)
        if comparison is not None:
            before,report=comparison
            write("before.json",before)
            write("rehearsal.json",report)
        poem="\n".join([d["title"],d["address"],""]+[r["text"] for r in proof["lines"]]+["",d["signature"],""])
        (stage/"letter.txt").write_text(poem,encoding="utf8")
        if not text_only:
            try:
                import fitz
            except ImportError:
                raise DraftError("印制 PDF 需要 PyMuPDF；可用 --text-only 导出文本与校样 JSON")
            PrintShop(fitz).render(d,proof,stage,comparison)
        stage.rename(destination)


class PrintShop:
    def __init__(self,fitz):
        self.pdf=fitz
        self.cjk=fitz.Font("cjk")
        self.roman=fitz.Font("tiro")
        self.mono=fitz.Font("cour")
        self.page=None

    def words(self,x,y,s,size=12,color=INK,font=None):
        if not s:
            return
        font=font or self.cjk
        if any(not font.has_glyph(ord(c)) and not c.isspace() for c in s):
            raise DraftError("印刷字体不含稿中某个字符，可加 --text-only 导出完整 UTF-8 原文")
        tw=self.pdf.TextWriter(self.page.rect)
        tw.append((x,y),s,font=font,fontsize=size)
        tw.write_text(self.page,color=color)

    def rule(self,x1,y1,x2,y2,color=LINE,width=.6):
        self.page.draw_line((x1,y1),(x2,y2),color=color,width=width)

    def wrapped(self,s,size,width):
        chunks=[]
        part=""
        for c in s:
            if part and self.cjk.text_length(part+c,fontsize=size)>width:
                chunks.append(part)
                part=""
            part+=c
        return chunks+[part] if part else chunks

    def new_page(self,doc,proof=False):
        self.page=doc.new_page(width=W,height=H)
        self.page.draw_rect(self.page.rect,color=None,fill=PAPER)
        self.words(38,36,"双 岸 书 简",10,INK)
        self.words(311,35,"AUTHOR PROOF" if proof else "RIVER POST",9,MUTED,self.mono)
        self.rule(38,48,462,48)
        self.rule(38,633,462,633)
        self.words(38,651,"校样留存" if proof else "渡口往来信",9,MUTED)
        self.words(434,652,f"{doc.page_count:02}",11,RUST,self.roman)

    def waterline(self,offset):
        # Parallel surveyed shorelines; let the paper show through the channel.
        for k in range(7):
            pts=[]
            for j in range(95):
                x=38+424*j/94
                h=math.sin(j*.073+offset)*4+math.cos(j*.15+offset*.3)*2
                y=574+h+k*1.7+math.sin(j*.042+k*.35)*k*.65
                pts.append((x,y))
            self.page.draw_polyline(pts,color=(.36+k*.034,.48+k*.025,.46+k*.024),width=.55)

    def header(self,doc,d,proof=False):
        self.new_page(doc,proof)
        self.words(38,83,"校字簿" if proof else "渡口寄递",11,RUST)
        y=128
        for s in self.wrapped(d["title"],32,420):
            self.words(36,y,s,32)
            y+=39
        return y

    def reader(self,d,proof):
        doc=self.pdf.open()
        y=self.header(doc,d)+5
        for s in self.wrapped(d["address"],12,415):
            self.words(39,y,s,12,MUTED)
            y+=19
        y+=41
        for row in proof["lines"]:
            chunks=self.wrapped(row["text"],15,412)
            if y+23*(len(chunks)-1)>525:
                self.waterline(1)
                self.new_page(doc)
                y=96
            for s in chunks:
                self.words(40,y,s,15)
                y+=23
            y+=15
        signature=self.wrapped(d["signature"],11,323)
        if y+16*len(signature)>540:
            self.waterline(1)
            self.new_page(doc)
            y=102
        y+=15
        for s in signature:
            self.words(461-self.cjk.text_length(s,fontsize=11),y,s,11,MUTED)
            y+=16
        self.waterline(sum(ord(c) for c in d["title"])%7)
        return doc

    def proof(self,d,p):
        doc=self.pdf.open()
        y=self.header(doc,d,True)
        self.words(38,y,"首岸 ↓   "+p["head"],15)
        self.words(38,y+25,"尾岸 ↓   "+p["tail"],15,RUST)
        y+=61
        for i,r in enumerate(p["lines"],1):
            clean=letters(r["text"])
            fields=f"{i:02}    {clean[0]}  /  {clean[-1]}     {r['id']}"+("   已锁" if str(i) in p["locks"] else "")
            label="主物象  "+r["image"]+"     意群  "+("・".join(r["tags"]) or "无")
            chips=self.wrapped(label,10,416)
            verse=self.wrapped(r["text"],12,416)
            height=40+18*len(verse)+14*len(chips)
            if y+height>604:
                self.new_page(doc,True)
                y=80
            self.rule(38,y-13,462,y-13)
            self.words(38,y+5,fields,11,RUST)
            y+=25
            for s in verse:
                self.words(38,y,s,12)
                y+=18
            for s in chips:
                self.words(38,y,s,10,MUTED)
                y+=14
            y+=15
        labels=[f"{tag} {p['usage'].get(tag,0)}／{cap}" for tag,cap in p["budgets"].items()]
        budget_lines=self.wrapped("意群用量     "+("     ".join(labels) or "无上限"),11,414)
        for s in budget_lines:
            if y>600:
                self.new_page(doc,True)
                y=80
            self.words(38,y,s,11)
            y+=17
        return doc

    def comparison(self,d,report):
        doc=self.pdf.open()
        y=self.header(doc,d,True)
        by_id={r["id"]:r for r in d["bank"]}
        option=report["choices"][report["selected"]-1]
        k=len(report["choices"])
        count=f"至少 {k+1}" if report["more_than_listed"] else str(k)
        self.words(38,y,"改稿对读",16,RUST)
        y+=24
        self.words(38,y,f"试锁第 {report['requested']['row']} 行   /   至少换 {report['minimum_changes']} 行",12)
        y+=19
        self.words(38,y,f"同成本方案 {count} 种，本页采用第 {option['choice']} 种。",11,MUTED)
        y+=37

        def paragraph(text,size,color):
            nonlocal y
            for chunk in self.wrapped(text,size,410):
                if y>601:
                    self.new_page(doc,True)
                    y=76
                self.words(38,y,chunk,size,color)
                y+=size+7

        evidence={x["row"]:x for x in report["displacements"]}
        if not option["changed"]:
            paragraph("与底稿逐行相同，此次只确认了锁。",13,INK)
        for i in option["changed"]:
            if y>477:
                self.new_page(doc,True)
                y=80
            self.rule(38,y-15,462,y-15)
            paragraph(f"第 {i} 行    "+("作者指定" if i==report["requested"]["row"] else "连带改行"),11,RUST)
            paragraph("原　"+by_id[report["previous"][i-1]]["text"],12,MUTED)
            paragraph("改　"+by_id[option["ids"][i-1]]["text"],13,INK)
            if i in evidence:
                item=evidence[i]
                if item["keeping"]=="impossible":
                    core=item["certificate"]
                    where="、".join(str(r["row"]) for r in core["rows"])
                    note=f"若保留原句，第 {where} 行合用无解。"+"。".join(core["reason"])+"。"
                else:
                    price=len(item["changes_if_kept"])
                    note=f"若保留原句，可另排一版，共换 {price} 行。"
                paragraph(note,10,MUTED)
            y+=17
        others=[opt for opt in report["choices"] if opt["choice"]!=option["choice"]]
        if others:
            if y>520:
                self.new_page(doc,True)
                y=80
            self.rule(38,y-12,462,y-12)
            paragraph("同样少改，还可这样写",13,RUST)
            for other in others:
                if y>537:
                    self.new_page(doc,True)
                    y=80
                paragraph(f"方案 {other['choice']}　与本页相异的句子",10,MUTED)
                for i,(a,b) in enumerate(zip(option["ids"],other["ids"]),1):
                    if a!=b:
                        paragraph(f"第 {i} 行　"+by_id[b]["text"],12,INK)
            if report["more_than_listed"]:
                paragraph("以上列出前八种，尚有其他同成本方案。",10,MUTED)
        return doc

    def render(self,d,proof,stage,comparison=None):
        pages=[("letter",self.reader,d,proof),("proof",self.proof,d,proof)]
        if comparison is not None:
            before,report=comparison
            pages.append(("comparison",self.comparison,before,report))
        for name,method,source,details in pages:
            with method(source,details) as doc:
                doc.set_metadata({"title":d["title"]+("／校样" if name=="proof" else ""),"creator":"双岸书简"})
                doc.subset_fonts()
                doc.save(stage/(name+".pdf"),garbage=4,deflate=True,no_new_id=True)
