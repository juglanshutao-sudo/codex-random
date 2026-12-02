"""Executable single-pixel oracle for group opacity, no GUI or source files."""
from PIL import Image

def chip(rgb):
    return Image.new("RGBA", (1, 1), (*rgb, 255))

def over(back, front, opacity):
    upper = front.copy()
    upper.putalpha(upper.getchannel("A").point(lambda a: int(a * opacity + 0.5)))
    return Image.alpha_composite(back, upper)

white, red, blue = chip((255, 255, 255)), chip((255, 0, 0)), chip((0, 0, 255))
isolated = over(white, over(red, blue, 1), 0.5).getpixel((0, 0))
through = over(over(white, red, 0.5), blue, 0.5).getpixel((0, 0))
assert isolated == (127, 127, 255, 255)
assert through == (127, 63, 191, 255)
print("isolated", isolated, "pass-through", through)
