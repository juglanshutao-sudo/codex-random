"""Build a composite boundary fixture in a Writer-produced document shell."""
import io
from pathlib import Path
import struct
import zlib

from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches


ROOT = Path(__file__).resolve().parents[1]


def schedule_image():
    width, height = 144, 26
    def chunk(kind, data):
        return (struct.pack(">I", len(data)) + kind + data
                + struct.pack(">I", zlib.crc32(kind + data)))
    pixels = bytearray()
    for y in range(height):
        pixels.append(0)
        for x in range(width):
            on_route = 13 <= y <= 15 and 13 <= x <= 131
            terminal = any((x-c)**2 + (y-14)**2 <= 25 for c in (13, 131))
            rgb = (22, 82, 91) if on_route or terminal else (231, 241, 237)
            pixels.extend(rgb)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">2I5B", width, height, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(pixels)) + chunk(b"IEND", b""))


def change(paragraph, kind, rid, pieces, author):
    wrapper = OxmlElement("w:" + kind)
    for k, v in (("id", str(rid)), ("author", author), ("date", "2026-05-14T09:30:00Z")):
        wrapper.set(qn("w:" + k), v)
    paragraph._p.append(wrapper)
    for text, style in pieces:
        run = paragraph.add_run(text)
        if style:
            setattr(run, style, True)
        wrapper.append(run._r)
        if kind == "del":
            for t in run._r.findall(qn("w:t")):
                t.tag = qn("w:delText")


def build(destination):
    doc = Document(ROOT / "examples/notice.docx")
    for p in list(doc.paragraphs):
        p._p.getparent().remove(p._p)
    doc.core_properties.title = "渡口夜航通告"
    h = doc.sections[0].header.paragraphs[0]
    h.add_run("港务处 / ")
    change(h, "del", 10, [("试行", "")], "许宁")
    change(h, "ins", 11, [("发布", "")], "许宁")
    doc.add_paragraph().add_run("渡口夜航通告").bold = True
    p = doc.add_paragraph("最后一班从北岸开出的时间为")
    change(p, "del", 12, [(" 17", ""), (":10 ", "italic")], "陆遥")
    change(p, "ins", 13, [(" 18", ""), (":20 ", "bold")], "陆遥")
    p.add_run("，请在栈桥验票。")
    p = doc.add_paragraph()
    change(p, "ins", 14, [("团体乘客请提前到场。", "")], "陆遥")
    p = doc.add_paragraph()
    change(p, "del", 15, [("临时登船牌仍然有效。", "")], "许宁")
    t = doc.add_table(rows=2, cols=2)
    t.cell(0, 0).text = "站点"
    t.cell(0, 1).text = "候船厅"
    t.cell(1, 0).text = "北岸"
    p = t.cell(1, 1).paragraphs[0]
    change(p, "del", 16, [("东厅", "")], "陆遥")
    change(p, "ins", 17, [("西厅", "")], "陆遥")
    doc.add_picture(io.BytesIO(schedule_image()), width=Inches(2))
    f = doc.sections[0].footer.paragraphs[0]
    f.add_run("运营记录 ")
    change(f, "ins", 18, [("B", "")], "许宁")
    doc.save(destination)


if __name__ == "__main__":
    build(ROOT / "examples/ferry.docx")
