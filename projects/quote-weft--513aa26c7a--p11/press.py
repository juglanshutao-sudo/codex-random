"""A4 worksheet and answer proof. Coordinates use a 210 × 297 mm page."""
from string import ascii_letters, ascii_uppercase
from xml.etree import ElementTree as ET
from textwrap import wrap
import re


def sheet(edition, filled):
    draft = edition["draft"]
    root = ET.Element("svg", {"xmlns": "http://www.w3.org/2000/svg", "width": "210mm",
                              "height": "297mm", "viewBox": "0 0 794 1123", "role": "img"})
    ET.SubElement(root, "title").text = draft["title"] + (" — answer proof" if filled else " — worksheet")
    def node(tag, **attrs):
        return ET.SubElement(root, tag, {k.replace("_", "-"): str(v) for k, v in attrs.items()})

    def text(x, y, value, size, font="sans-serif", color="#253d39", **kw):
        item = node("text", x=x, y=y, font_size=size, font_family=font, fill=color, **kw)
        item.text = value
        return item

    def line(x1, y1, x2, y2, color="#687673"):
        node("line", x1=x1, y1=y1, x2=x2, y2=y2, stroke=color, stroke_width=1)

    ink, accent = "#263735", "#21594e"
    node("rect", x=0, y=0, width=794, height=1123, fill="white")
    text(52, 54, "QUOTE WEFT   /   PAPER ACROSTICS", 12, color=accent, letter_spacing=2)
    text(742, 54, "ANSWER PROOF" if filled else "WORKSHEET", 12,
         text_anchor="end", font_weight="bold")
    line(52, 69, 742, 69, accent)
    title = draft["title"]
    title_units = sum(1.3 if c in "WM@%" else 1.0 for c in title)
    size = min(43, 1000 / len(title))
    if len(title) > 17:
        size = min(size, 687 / title_units)
    text(52, 121, title, size, font="serif", color=ink)
    text(52, 154, "Solve the clues. Copy each letter to its matching number in the quotation.", 15)
    text(52, 175, "Read the first letters of the answers from top to bottom for the signature.", 15)
    text(52, 222, "THE QUOTATION", 12, color=accent, letter_spacing=2, font_weight="bold")

    def cell(x, y, width, number, char, zone):
        node("rect", x=x, y=y, width=width, height=35, fill="white", stroke="#6d7d79",
             stroke_width=1, data_zone=zone, data_number=number)
        text(x+3, y+10, str(number), 9, color=ink)
        if filled:
            text(x+width/2, y+29, char, 19, font="serif", text_anchor="middle",
                 data_letter=char, data_zone=zone, data_number=number)

    x, y, number = 52, 240, 0
    def advance(char):
        if char in ascii_letters: return 28
        return 11 if char == " " else 13
    for token in re.findall(r" +|[^ ]+", draft["quote"]):
        length = sum(map(advance, token))
        if token.strip() and length <= 690 and x > 52 and x+length > 742:
            x, y = 52, y+44
        for char in token:
            width = advance(char)
            if x + width > 742:
                x, y = 52, y+44
            if char in ascii_letters:
                number += 1
                cell(x, y, width, number, char.upper(), "quote")
            elif char != " ":
                text(x+width/2, y+28, char, 19, font="serif", text_anchor="middle")
            x += width
    # The last line of the quote fixes the space available to the clue table.
    # Keep the writing cells full-sized; tighten the white space before them.
    footer = 1056
    clearance = 28
    clue_lines = []
    for answer in edition["answers"]:
        clue = draft["bank"][answer]
        lines = wrap(clue, width=60)
        # Very wide runs need a shorter line in a proportional face. A single
        # long word between two short ones can also create a third line.
        if len(lines) > 2 or any(sum(16 if c in "WM@%" else 12 for c in part) > 645 for part in lines):
            lines = wrap(clue, width=38)
            if len(lines) > 2:
                lines = [clue[:36], clue[36:]]
        clue_lines.append(lines)
    count = len(clue_lines)
    natural_bottom = y + 85 + 21 + (count - 1) * 102 + 84
    compact = natural_bottom > footer - clearance
    y += 60 if compact else 85
    text(52, y, "THE CLUES", 12, color=accent, letter_spacing=2, font_weight="bold")
    y += 21
    if compact:
        offsets = [32 + 17*(len(lines)-1) for lines in clue_lines]
        total_height = sum(offset + 35 for offset in offsets)
        gap = min(18, (footer-clearance-y-total_height)//max(1, count-1))
    else:
        offsets, gap = [49] * count, 18
    for i, (answer, numbers) in enumerate(zip(edition["answers"], edition["numbers"])):
        line(52, y, 742, y, "#a8b3ae")
        text(52, y+29, ascii_uppercase[i], 24, font="serif", color=accent)
        for j, sentence in enumerate(clue_lines[i]):
            text(95, y+24+j*17, sentence, 15)
        box_y = y+offsets[i]
        for j, (char, n) in enumerate(zip(answer, numbers)):
            cell(95+j*31, box_y, 31, n, char, "answer")
        y = box_y + 35 + gap
    line(52, footer, 742, footer, accent)
    text(52, 1084, "EDITION   " + edition["revision"][:12].upper(), 11, letter_spacing=1)
    text(742, 1084, ("SIGNATURE   " + draft["signature"]) if filled else "QUOTE WEFT   /   1",
         11, letter_spacing=1, text_anchor="end")
    return ET.tostring(root, encoding="unicode", xml_declaration=False) + "\n"
