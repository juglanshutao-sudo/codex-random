"""Minimal V0 experiment, using an independent table decoder."""
from pathlib import Path
from fontTools.ttLib import TTFont
with TTFont(Path(__file__).resolve().parents[1]/'samples/soundings.ttf') as font:
    layers=font['COLR'].ColorLayers
    trace={name:[(layer.name,layer.colorID) for layer in chain] for name,chain in layers.items()}
    print(trace)
    assert [c for _,c in trace['sound']]==[0,1,65535]
    assert [c for _,c in trace['shoal']]==[1,65535,2]
    assert [c for _,c in trace['beacon']]==[0,1]
    pal=font['CPAL'].palettes
    assert pal[0][0]==pal[0][2] and pal[0][4]==pal[1][0]
    assert pal[0][1].alpha==204 and pal[1][1].alpha==220
    print('palette 0',list(map(str,pal[0])))
    print('palette 1',list(map(str,pal[1])))
    print('V0 oracle verified 3 ranges, 2 overlapping palettes and inherited foreground')
