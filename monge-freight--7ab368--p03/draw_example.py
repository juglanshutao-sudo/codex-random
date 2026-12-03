"""Render the fixed classroom example. Output is deterministic and uses no fonts on disk."""
import json
from pathlib import Path
from tariffs import at_fee, breakpoints, envelope
from freight import parse_case

ROOT = Path(__file__).resolve().parent


def figure():
    params = parse_case(json.loads((ROOT/'examples/sensitivity.json').read_text()))
    report = envelope(*params,2,2)
    left, bottom, sx, sy = 72, 288, 54, 10
    def xy(x,y):
        return f'{left+float(x)*sx:g},{bottom-float(y)*sy:g}'
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 790 364" role="img">',
           '<title>Optimal cost as one lane becomes more expensive</title>',
           '<desc>With two shipments on this lane initially, the best plan drops to one above a surcharge of 2, and none above 8.</desc>',
           '<rect width="790" height="364" fill="#faf8f4"/>',
           '<g fill="#202e36" font-family="sans-serif">',
           '<text x="26" y="34" font-size="21">What does a surcharge change?</text>',
           '<text x="26" y="57" font-size="14">Supply and demand (1,1,2) · surcharge on the last diagonal cell</text>']
    for val in (0,5,10,15,20):
        y=bottom-val*sy
        svg.extend([f'<path d="M{left} {y} h 660" fill="none" stroke="#dfded7"/>',
                    f'<text x="55" y="{y+5}" text-anchor="end" font-size="13">{val}</text>'])
    for x in range(0,13,2):
        svg.append(f'<text x="{left+sx*x}" y="311" text-anchor="middle" font-size="13">{x}</text>')
    end=12
    svg.append('<defs><clipPath id="plot"><rect x="72" y="85" width="656" height="207"/></clipPath></defs><g clip-path="url(#plot)">')
    for b in report['bands']:
        path=' '.join(xy(x,b['base_cost']+b['units']*x) for x in (0,end))
        svg.append(f'<polyline points="{path}" fill="none" stroke="#928b80" stroke-dasharray="4 4"/>')
    svg.append('</g>')
    xs = breakpoints(report)+[end]
    pts=' '.join(xy(x,at_fee(report,x)['optimum_cost']) for x in xs)
    svg.append(f'<polyline points="{pts}" fill="none" stroke="#006966" stroke-width="5"/>')
    for x in xs[1:-1]:
        cx,cy=xy(x,at_fee(report,x)['optimum_cost']).split(',')
        svg.append(f'<circle cx="{cx}" cy="{cy}" r="5" stroke="#fff" fill="#ad4431"/>')
    svg.extend(['<text x="635" y="338" font-size="14">Surcharge / unit</text>',
                '<text x="25" y="81" font-size="13">Cost</text>',
                '<text x="140" y="272" font-size="14">2 units</text>',
                '<text x="330" y="237" font-size="14">1 unit</text>',
                '<text x="590" y="208" font-size="14">0 units</text>',
                '</g></svg>'])
    return '\n'.join(svg)+'\n'


if __name__ == '__main__':
    print(figure(),end='')
