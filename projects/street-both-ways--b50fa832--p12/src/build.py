from pathlib import Path
from html import escape as e
import json,base64
from story import STOPS,OBJECTS,OUTPUTS

here=Path(__file__).resolve().parent
def linear(direction):
    d=direction==1
    voice='小禾 · 2024' if d else '阿梁 · 1998'
    route=range(9) if d else range(8,-1,-1)
    out=[f'<details><summary>{voice}　{"街口往码头" if d else "码头往街口"}</summary><div class="linear-route">']
    for i in route:
        name,_,_,common,daughter,mother=STOPS[i]
        out.append(f'<h3>{name}</h3><p>{e(daughter if d else mother)}</p><p>{e(common)}</p>')
        if i==4: out.append('<p>'+('她签过的每一张纸，家里都夹在账本里。我来找的是对方的名字。' if d else '她们明天一早就要走。空着也好，不欠我们一笔写得出的账。')+'</p>')
        if i in OBJECTS:
            obj=OBJECTS[i]
            out.append(f'<details><summary>翻看{obj["name"]}</summary><p>{obj["front"]}</p><p>{obj["d" if d else "m"]}</p></details>')
    out.append('<h3>寄一件旧物</h3><p>多年后，江湾轮渡停航。母女相约在码头，将旧物拍成照片，给对方留一条短信。</p>')
    for end in OUTPUTS.values():
        out.append(f'<details><summary>寄出{end[0]}</summary><p>{end[2 if d else 3]}</p><p>—— {voice.split(" · ")[0]}</p></details>')
    return ''.join(out)+'</div></details>'
lin=linear(1)+linear(-1)
data=dict(stops=STOPS,objects=OBJECTS,outputs=OUTPUTS,linear=lin,
    art='data:image/webp;base64,'+base64.b64encode((here/'ferry.webp').read_bytes()).decode())
page=(here/'page.html').read_text()
for key,val in [('/*STYLE*/',(here/'site.css').read_text()),('__LINEAR__',lin),('__DATA__',json.dumps(data,ensure_ascii=False).replace('</','<\\/')),('/*ENGINE*/',(here/'engine.js').read_text()),('/*APP*/',(here/'app.js').read_text())]:
    page=page.replace(key,val)
(here.parent/'index.html').write_text(page)
