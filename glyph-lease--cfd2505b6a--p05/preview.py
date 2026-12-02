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
    from PIL import Image, ImageDraw
    # Keep one end-to-end pass; the controller starts with a cleared window.
    pitch, margin = 5, 10
    images = []
    for snap in frames:
        image = Image.new("RGB", (w*6*pitch + 2*margin, h*10*pitch + 2*margin), "#bed0a2")
        pen = ImageDraw.Draw(image)
        for i, glyph in enumerate(snap.pixels):
            row, col = divmod(i, w)
            for y, bits in enumerate(glyph):
                for x in range(5):
                    left = margin + (col*6+x)*pitch
                    top = margin + (row*10+y)*pitch
                    color = "#1d4235" if bits & (16 >> x) else "#b1c699"
                    pen.rectangle((left, top, left+pitch-2, top+pitch-2), fill=color)
        images.append(image)
    # GIF delays use centiseconds; retain original integer times in WAIT.
    images[0].save(path, format="GIF", save_all=True, append_images=images[1:],
                   duration=[max(10, (s.ms+5)//10*10) for s in frames], disposal=1)
