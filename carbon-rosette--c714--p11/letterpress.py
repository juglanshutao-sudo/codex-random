"""Common typography and vector paths for the three printed leaves."""
from xml.sax.saxutils import escape

SERIF = "Georgia, DejaVu Serif, serif"
SANS = "Arial, Liberation Sans, sans-serif"
MONO = "Courier New, Liberation Mono, monospace"


def path(poly):
    return 'M'+' '.join(f'{x:.4f},{y:.4f}' for x,y in poly)+'Z'


def text(x,y,label,size,font,extra=''):
    return f'<text x="{x}" y="{y}" font-family="{font}" font-size="{size}" {extra}>{escape(str(label))}</text>'


def label(x,y,s,extra=''):
    return text(x,y,s,12,MONO,'letter-spacing="1" '+extra)


def mix(a,b,t):
    channels = (round(int(a[i:i+2],16)*(1-t)+int(b[i:i+2],16)*t) for i in (1,3,5))
    return '#'+''.join(f'{c:02x}' for c in channels)


