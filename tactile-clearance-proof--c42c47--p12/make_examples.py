from pathlib import Path
import json
def build(revised):
    events=json.loads(Path('examples/events.json').read_text())
    points=[(key,(lon+124)*12+5,(40-lat)*12+5) for key,lon,lat in events]
    elements=[f'<circle id="{i}" data-role="point" cx="{x:.6f}" cy="{y:.6f}" r="2" fill="#152e37"/>' for i,x,y in points]
    for degree in [123,122,121,120,119,118]:
        x=(124-degree)*12+5
        spans=[(6,91)]
        if revised:
            # Lift the grid around the symbol, preserving the geographic position.
            for _,px,py in points:
                if abs(px-x)<5.6:
                    spans=[pair for a,b in spans for pair in [(a,min(b,py-6)),(max(a,py+6),b)] if pair[1]>pair[0]]
        for k,(a,b) in enumerate(spans):
            elements.append(f'<line id="W{degree}-{k}" data-role="grid" data-family="longitude" data-track="W{degree}" x1="{x}" y1="{a}" x2="{x}" y2="{b}" stroke="#687e80" stroke-width=".6" stroke-linecap="round"/>')
    return '<svg xmlns="http://www.w3.org/2000/svg" width="93mm" height="96mm" viewBox="0 0 93 96">\n'+'\n'.join(elements)+'</svg>\n'
for name,flag in [('before',False),('after',True)]:
    path=Path('examples')/(name+'.svg')
    if not path.exists(): path.write_text(build(flag))
