"""WCAG relative-luminance contrast for the reviewed ticket and its replacement."""
def luminance(hex_color):
    channels = [int(hex_color[i:i+2], 16) / 255 for i in (0, 2, 4)]
    r,g,b = [c / 12.92 if c <= .04045 else ((c+.055)/1.055)**2.4 for c in channels]
    return .2126*r + .7152*g + .0722*b

for name, ink, ground, must_pass in (
    ("Early capture / gradient edge", "665a49", "463329", False),
    ("Early capture / gradient center", "665a49", "775039", False),
    ("V1 scoped class / paper", "665a49", "f5efe3", True),
    ("V2 active oven ticket", "443118", "e8d7b5", True),
    ("V2 paused oven ticket", "6b2f1f", "f4dccb", True),
):
    a,b=sorted([luminance(ink),luminance(ground)])
    ratio=(b+.05)/(a+.05)
    print(f"{name}: #{ink}/#{ground} = {ratio:.2f}:1")
    assert (ratio >= 4.5) == must_pass
