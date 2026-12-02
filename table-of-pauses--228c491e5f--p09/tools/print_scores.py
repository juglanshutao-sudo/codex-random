"""Set four A4 handouts using PyMuPDF, fontTools and embedded Chinese fonts."""
import io
import json
from pathlib import Path
import subprocess

import fitz
from fontTools import subset
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "print"
INK = "#172d31"
GREEN = "#315d5d"
SMALL = "#425d5e"
SERIF = "Noto Serif CJK SC"
SANS = "Noto Sans CJK SC"
WIDTH, HEIGHT = 595.28, 841.89
X, RIGHT = 46, 549
SPAN = RIGHT - X


def load(name):
    return json.loads((ROOT / "scores" / f"{name}.json").read_text())


def rgb(color):
    return tuple(int(color[n:n+2], 16) / 255 for n in (1, 3, 5))


def prepare_fonts():
    alphabet = Path(__file__).read_text() + "".join(p.read_text() for p in (ROOT / "scores").glob("*.json"))
    fonts = {}
    for family in (SERIF, SANS):
        for bold in (False, True):
            query = family + (":style=Bold" if bold else ":style=Regular")
            match = subprocess.check_output(["fc-match", "-f", "%{file}\n%{index}", query], text=True)
            path, index = match.strip().splitlines()
            font = TTFont(path, fontNumber=int(index))
            options = subset.Options()
            options.retain_gids = True
            sub = subset.Subsetter(options=options)
            sub.populate(text=alphabet)
            sub.subset(font)
            data = io.BytesIO()
            font.save(data)
            key = ("Serif" if family == SERIF else "Sans") + ("B" if bold else "R")
            fonts[(family, bold)] = (key, data.getvalue(), fitz.Font(fontbuffer=data.getvalue()))
    return fonts


class Sheet:
    def __init__(self, name, fonts):
        self.name = name
        self.fonts = fonts
        self.doc = fitz.open()
        self.doc.set_metadata({"title": "空椅 · " + name})
        self.page = None

    def new_page(self):
        self.page = self.doc.new_page(width=WIDTH, height=HEIGHT)
        for key, data, _ in self.fonts.values():
            self.page.insert_font(fontname=key, fontbuffer=data)

    def finish(self):
        self.doc.save(OUT / (self.name + ".pdf"), garbage=4, deflate=True)
        self.doc.close()

    def rule(self, x, y, w, color=GREEN, weight=0.7):
        self.page.draw_line((x,y), (x+w,y), color=rgb(color), width=weight)

    def box(self, x, y, w, h, color, outline=False):
        self.page.draw_rect((x,y,x+w,y+h), color=rgb(color), fill=None if outline else rgb(color), width=1.2 if outline else 0)

    def words(self, x, y, words, width, size=11, color=INK, bold=False, face=SANS, spacing=2.1):
        key, _, font = self.fonts[(face,bold)]
        pending = ""
        height = size * 1.2 + spacing
        for char in words:
            if pending and font.text_length(pending+char, fontsize=size)>width:
                # Do not put closing punctuation at the beginning of a line.
                carry = pending[-1] if char in "，。！、？）》’；：" else ""
                line = pending[:-1] if carry else pending
                self.page.insert_text((x, y+size), line, fontsize=size, fontname=key, color=rgb(color))
                pending = carry
                y += height
            pending += char
        if pending:
            self.page.insert_text((x, y+size), pending, fontsize=size, fontname=key, color=rgb(color))
            y += height
        return y

    def header(self, label, right, color=GREEN):
        self.new_page()
        self.rule(X, 37, SPAN, color, 2.4)
        self.words(X, 43, label, 310, 9, color, True)
        self.words(421, 43, right, 129, 9, color, True)

    def footer(self, left, right, body_end):
        assert body_end < 782, f"body would overlap footer at {body_end}"
        self.rule(X, 790, SPAN)
        self.words(X, 797, left, 375, 8.7, SMALL)
        self.words(453, 797, right, 96, 8.7, SMALL)

    def map(self, top):
        x = X + 11
        self.box(x+29, top+31, 115, 47, "#536b68", True)
        self.box(x+71, top+8, 32, 13, "#536b68", True)
        self.rule(x+68, top+25, 38)
        self.words(x+109, top+5, "北 空椅", 55, 8.3)
        self.words(x, top+45, "西", 22, 9)
        self.words(x+151, top+45, "东", 22, 9)
        self.words(x+38, top+45, "杯", 16, 10)
        self.words(x+75, top+46, "内区", 38, 8, SMALL)
        self.words(x+125, top+45, "纸", 16, 10)
        self.words(x+56, top+80, "南 收凳人", 70, 9)

    def setup(self, data):
        self.header("渡口交接簿　/　围桌动作剧", "摆台页　·　可公开")
        self.words(X, 66, "空椅", 134, 40, bold=True, face=SERIF)
        self.words(X+135, 99, data["subtitle"], 340, 15, face=SERIF)
        y = self.words(X, 140, data["premise"], SPAN, 12.5, face=SERIF) + 9
        self.box(X, y, SPAN, 103, "#eef2ed")
        self.map(y)
        self.words(X+194, y+8, "值班室的桌子", 288, 12, GREEN, True)
        self.words(X+194, y+32, data["equipment"], 287, 10)
        y = self.words(X, y+110, data["setup"], SPAN, 11.5) + 12
        for label, text in data["rules"]:
            self.rule(X, y, SPAN, "#a7b6af")
            self.words(X, y+6, label, 43, 12, GREEN, True)
            y = self.words(X+49, y+5, text, SPAN-49, 11.8) + 10
        y = self.words(X, y+2, "无声排演　" + data["access"], SPAN, 11.5, SMALL)
        self.footer("摆台后把各自的私谱收在自己一侧。", "空椅　/　1 · 2", y)

    def private(self, card):
        tone = card["color"]
        self.header("渡口交接簿　/　只供本人", "私谱　·　" + card["object"], tone)
        self.words(X, 64, card["name"], 240, 34, bold=True, face=SERIF)
        self.words(X+148, 84, card["surname"], 190, 16, face=SERIF)
        self.box(X, 120, 3, 48, tone)
        y = self.words(X+13, 118, card["memory"], SPAN-15, 11.8, face=SERIF)
        y = self.words(X+13, y+2, card["charge"], SPAN-15, 10.8, face=SERIF)
        cup_paper = card["id"] != "chair"
        y = self.words(X, max(173, y+5), card["ready"], SPAN, 11.3, tone, True) + 7
        cue = ("看见收凳人句毕点头再起手。看对方记号在外侧还是桌心，选下面一句。" if cup_paper
               else "开场句后点头。两枚记号都到才领停顿，合幕句后平掌，三手捏沿再举拳。")
        y = self.words(X, y, cue, SPAN, 11.4, tone) + 10
        for numeral, act in zip(("I", "II", "III"), card["acts"]):
            self.rule(X, y, SPAN, tone, 1.4)
            self.words(X, y+5, numeral, 28, 13, tone, face=SERIF)
            y = self.words(X+31, y+1, act["title"], 400, 19, tone, True, SERIF) + 3

            def direction(label, words, top):
                self.words(X, top, label, 49, 10.2, tone, True)
                return self.words(X+53, top, words, SPAN-53, 12.1) + 3

            def speech(label, key, top):
                self.words(X, top+3, label, 48, 10.3, tone, True)
                return self.words(X+53, top, act[key], SPAN-53, 14.8, face=SERIF) + 2

            if cup_paper:
                y = direction("起　手", act["action"], y)
                y = speech("尚　未", "first", y)
                y = speech("已　经", "second", y)
                y = direction("余　拍", act["rest"], y + 2)
                y += 16
            else:
                y = direction("举　指", act["opening"], y)
                y = speech("开幕句", "call", y)
                y = direction("等一拍", act["hold"], y)
                if act["hold"] != act["silent_hold"]:
                    y = direction("无　声", act["silent_hold"], y)
                y = direction("收　势", act["action"], y)
                y = speech("合幕句", "seal", y)
                y += 6
        self.footer("三次松手，第四把椅子留在原处。", "空椅　/　2 · 2", y)

    def notes(self, data):
        self.header("渡口交接簿　/　散场后打开", "可共同填写　·　可留白")
        self.words(X, 68, "当班纪要", SPAN, 34, bold=True, face=SERIF)
        self.words(X, 135, "桌沿松开以后，你记得谁先动了手？三个人可以写出不同的顺序。",
                   SPAN, 12.5, face=SERIF)
        self.words(X, 172, "地点 __________________　日期 ______________　记录人 ______________", SPAN, 11)
        self.words(X, 198, "□ 三人现场演出　　　□ 个人读谱　　　□ 数字角色演算", SPAN, 11)
        y = 244
        for index, act in enumerate(data["acts"], 1):
            self.rule(X, y, SPAN)
            self.words(X, y+3, f"{index}　{act}", 130, 16, GREEN, True, SERIF)
            self.words(X+122, y+8, "□ 杯先　　□ 票先　　□ 同起手　　□ 记不清", 378, 10.7)
            self.words(X, y+40, "无声或略过的动作 __________________　等了什么 ___________________", SPAN, 10.3)
            self.words(X, y+68, "抄下一句听见的话，或画下桌面最后的样子。", SPAN, 9.6, SMALL)
            self.rule(X, y+111, SPAN, "#bdc9c3", .5)
            y += 132
        self.words(X, y, "留给下一班", SPAN, 17, bold=True, face=SERIF)
        self.words(X, y+35, "哪一处提示看不见或容易错过？你希望怎样提示？", SPAN, 11)
        self.rule(X, y+90, SPAN, "#a7b6af", .6)
        self.footer("一场一页。空下的地方不用补写。", "空椅　/　演后单", y+90)


def main():
    OUT.mkdir(exist_ok=True)
    common = load("public")
    fonts = prepare_fonts()
    for role in ("cup", "paper", "chair"):
        sheet = Sheet(role, fonts)
        sheet.setup(common)
        sheet.private(load(role))
        sheet.finish()
    sheet = Sheet("after", fonts)
    sheet.notes(common)
    sheet.finish()


if __name__ == "__main__":
    main()
