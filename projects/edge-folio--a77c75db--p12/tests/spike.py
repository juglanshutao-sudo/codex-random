"""V0: prove the fold/trim mapping on asymmetric pixels before UI implementation."""
from PIL import Image


def run():
    width, count, pitch, bleed = 13, 7, 3, 2
    for side in ("recto", "verso"):
        source = Image.new("RGB", (width, count * pitch))
        for x in range(width):
            for y in range(count * pitch):
                source.putpixel((x, y), (11 * x, y * 7, (7 * x + 3 * y) % 255))
        proofs = []
        for leaf in range(count):
            row = leaf if side == "recto" else count - 1 - leaf
            face = Image.new("RGB", (pitch + bleed, width))
            for s in range(width):
                for r in range(pitch + bleed):
                    t = min(pitch - 1, r)
                    u = r if side == "recto" else pitch + bleed - 1 - r
                    face.putpixel((u, s), source.getpixel((s, row * pitch + t)))
            proofs.append(face)
        decoded = Image.new("RGB", source.size)
        for slot, face in enumerate(proofs if side == "recto" else reversed(proofs)):
            for t in range(pitch):
                for x in range(width):
                    u = t if side == "recto" else pitch + bleed - t - 1
                    decoded.putpixel((x, slot*pitch+t), face.getpixel((u, x)))
        bad = sum(decoded.getpixel((x,y)) != source.getpixel((x,y))
                  for x in range(width) for y in range(count*pitch))
        print(f"{side}: 7 asymmetric leaves, 2 px trim bleed, {bad}/273 pixels different")
        assert bad == 0


if __name__ == "__main__":
    run()
