"""A printable A4 repair ticket; line numbers and layers match ward.py."""
import html
import sys
import ward

def sheet(p):
    n=p["wires"]
    layers=ward.materialize(p,{})
    depth=len(layers)
    width=745
    lane_width=(width-135)/depth
    rows=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 {350+n*35+len(p["slots"])*31}" width="200mm" role="img"><title>{html.escape(p["title"])} · 修线题单</title>',
          '<style>text{font-family:system-ui,sans-serif;fill:#162b35}.wire{stroke:#7c8b87}.gate{stroke:#1b5464;stroke-width:4}</style>',
          '<rect width="100%" height="100%" fill="#fbf7e9"/>',
          '<text x="32" y="38" font-size="15">比较器修理间　/　诊断工单</text>',
          f'<text x="32" y="85" font-size="37" font-weight="bold">{html.escape(p["title"])}</text>',
          f'<text x="32" y="119">从左向右处理每层，小值流向较小线号。限改 {p["budget"]} 槽。</text>']
    for i in range(n):
        y=175+35*i
        rows.extend([f'<text x="32" y="{y+5}">线 {i}</text>',f'<path class="wire" d="M82 {y} H750"/>'])
    for i,layer in enumerate(layers):
        x=110+(i+.5)*lane_width
        rows.append(f'<text x="{x-12}" y="151">层{i}</text>')
        for a,b in layer:
            rows.append(f'<path class="gate" d="M{x} {175+35*a} V{175+35*b}"/>')
            for y in (175+35*a,175+35*b):
                rows.append(f'<circle cx="{x}" cy="{y}" r="5" fill="#1b5464"/>')
    y=202+n*35
    for name,s in p["slots"].items():
        choices="　".join(f'{i}={"空" if c is None else f"{c[0]}↔{c[1]}"}' for i,c in enumerate(s["choices"]))
        rows.append(f'<text x="32" y="{y}">{name} · 层{s["layer"]}　{choices}</text>')
        y+=31
    for line in ["旧网络出错输入　________________　　实际输出　________________",
                 "申请修改的位置和选项　________________________",
                 "怎样说明修后对所有输入都正确？　________________________"]:
        rows.append(f'<text x="32" y="{y+15}">{line}</text>'); y+=36
    return '\n'.join(rows+['</svg>'])

if __name__=="__main__":
    print(sheet(ward.puzzle(sys.argv[1])))
