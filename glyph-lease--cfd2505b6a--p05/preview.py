"""Pixel previews from interpreter snapshots, without access to source glyphs."""
def braille(glyph, half):
    weights = ((1, 8), (2, 16), (4, 32), (64, 128))
    chars = []
    for x in range(0, 5, 2):
        mask = 0
        for y, pair in enumerate(weights):
            for dx, weight in enumerate(pair):
                if x+dx < 5 and glyph[half*4+y] & (16 >> (x+dx)):
                    mask |= weight
        chars.append(chr(0x2800+mask) if mask else " ")
    return "".join(chars)


def terminal(snap, w, h):
    return "\n".join("│" + " ".join(braille(g, half) for g in snap.pixels[row*w:(row+1)*w]) + "│"
                     for row in range(h) for half in range(2))


def export_gif(path, frames, w, h):
    from io import BytesIO
    from PIL import Image, ImageDraw
    # One global palette permits independent full-screen image blocks.
    # Saving all frames through Pillow would coalesce adjacent identical images,
    # then overflow the GIF delay field on long, perfectly valid holds.
    pitch, margin = 5, 10
    palette = (190, 208, 162, 29, 66, 53, 177, 198, 153, 0, 0, 0)
    total_ms = emitted_cs = 0
    with open(path, "wb") as output:
        for n, snap in enumerate(frames):
            image = Image.new("P", (w*6*pitch + 2*margin, h*10*pitch + 2*margin), 0)
            image.putpalette(palette)
            pen = ImageDraw.Draw(image)
            for i, glyph in enumerate(snap.pixels):
                row, col = divmod(i, w)
                for y, bits in enumerate(glyph):
                    for x in range(5):
                        left = margin + (col*6+x)*pitch
                        top = margin + (row*10+y)*pitch
                        pen.rectangle((left, top, left+pitch-2, top+pitch-2),
                                      fill=1 if bits & (16 >> x) else 2)
            total_ms += snap.ms
            delay_cs = max(1, (total_ms+5)//10 - emitted_cs)
            emitted_cs += delay_cs
            block = BytesIO()
            image.save(block, format="GIF", optimize=False, duration=10*delay_cs, disposal=1)
            data = block.getvalue()
            # Header + logical screen descriptor + global colour table.
            start = 13 + 3*(2 << (data[10] & 7))
            if n == 0:
                output.write(data[:start])
            output.write(data[start:-1])  # GCE and image, excluding the trailer
        output.write(b";")
