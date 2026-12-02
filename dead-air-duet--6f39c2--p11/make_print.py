"""Typeset the paper game to separate, embedded-font PDFs with Chromium."""
import argparse
from html import escape as h
from pathlib import Path
from shutil import which
import tempfile

from duet import BASE, DEFAULT, QUESTIONS, initial, load_case, read_json, replay

CSS = """
@page{size:A4;margin:0} *{box-sizing:border-box} body{margin:0;color:#172826;
font:11pt/1.58 'Noto Sans CJK SC',sans-serif;-webkit-print-color-adjust:exact}
.sheet{position:relative;width:210mm;height:296.8mm;padding:15mm 17mm 18mm}
header,footer,.band,.phones,.pair,.three{display:flex;align-items:center;justify-content:space-between;gap:4mm}
header{padding-bottom:3mm;border-bottom:1.6pt solid #172826;font-size:10pt}
footer{position:absolute;bottom:10mm;left:17mm;right:17mm;padding-top:2mm;border-top:.7pt solid #546462;font-size:8pt}
.id,code,.code,.word,.num{font-family:'DejaVu Sans Mono',monospace;letter-spacing:.045em}
h1,h2,h3,p{margin:0}h1{font: bold 33pt/1.33 'Noto Serif CJK SC',serif;letter-spacing:.02em;margin:5mm 0 2mm}
h2{font:bold 15pt/1.45 'Noto Serif CJK SC',serif;margin:4mm 0 1.5mm}
p{margin:1.4mm 0}.intro{font-family:'Noto Serif CJK SC',serif;font-size:12pt;line-height:1.75}
.band{margin:4mm 0 3mm;border-block:1pt solid #637470;padding:2mm 0;font-size:9pt}
.grid{display:grid;grid-template-columns:repeat(5,1fr);gap:2mm}.cyl{border:1px solid #a3ada9;padding:1.5mm 2mm}.cyl b{font: bold 13pt monospace;margin-right:2mm}
.note{border-left:2.5pt solid #346458;padding:1.5mm 3.5mm;background:#eef2ef;margin:3mm 0}
.small{font-size:9.6pt}.clue{display:flex;gap:3mm;align-items:baseline;border-bottom:1px solid #b2bcb8;padding:2.4mm 0}
.clue strong{font:13pt monospace}.ledger{display:grid;grid-template-columns:1fr 1fr;column-gap:8mm}
.line{display:flex;align-items:center;gap:4mm;border-bottom:1px solid #b2bcb8;height:9mm}.rowid{font:8pt monospace;color:#51625f}
.word{font-size:14pt;letter-spacing:.17em}.box{height:4mm;width:4mm;border:1pt solid #283e38;display:inline-block;flex-shrink:0}
table{width:100%;border-collapse:collapse;font-size:10pt}th{text-align:left;border-block:1pt solid #52615d;font-weight:600;background:#edf1ed}td,th{padding:1.3mm 2mm}
td{border-bottom:1px solid #9eaaa5}.write td{height:9.5mm}.code{font-weight:bold}.answer{font-size:17pt;letter-spacing:.20em}
.tiles{display:flex;gap:2mm;margin:3mm 0}.tile{width:17mm;height:12mm;border:1pt solid #334e45;padding:.5mm 1mm;color:#53635f;font:8pt monospace}
.strong{font-weight:700}.spacer{margin-top:6mm}.form{border:1pt solid #60726a;border-radius:1.5mm;padding:2mm 4mm}
"""


def block(case, label, title, body, footer='两人纸本合作推理'):
    return f"""<!doctype html><html lang="zh-CN"><meta charset="utf-8"><style>{CSS}</style>
    <article class="sheet"><header><b>沉默电台双人案</b><span class="id">DEAD AIR DUET &nbsp; / &nbsp; {h(case['number'])}</span>
    <span>{h(label)}</span></header><h1>{h(title)}</h1>{body}<footer><b>{h(case['station'])} &nbsp;·&nbsp; {h(case['title'])}</b>
    <span>{h(footer)}</span></footer></article></html>"""


def cylinders(case):
    return '<div class="grid">' + ''.join(f'<div class="cyl"><b>{k}</b>{h(case["cylinders"][k])}</div>'
                                           for k in 'ABCDE') + '</div>'


def tiles():
    return '<div class="tiles">' + ''.join(f'<div class="tile">{i}</div>' for i in range(1,6)) + '</div>'


def rules(c):
    left, right = (h(r['name']) for r in c['roles'])
    return block(c,'共读 · 开局前',c['title'],f"""
    <p class="intro">{h(c['intro'])}</p>
    <div class="band"><b>两人同桌 · 两支笔</b><span>五只蜡筒</span><span>{c['budget']} 封电报</span></div>
    <h2>分发档案</h2><p>单面打印。01 号纸给{left}，02 号纸给{right}。两人中间放 03 电报簿。04 结算纸先扣下，05 演练局留到结束后。有屏风更好。封单前只许报电码、回电和「可封单」。</p>
    {cylinders(c)}
    <h2>发一封电报</h2><p>{left}先问，之后严格轮流。一封电报里，提问者从十组电码中选一组。第一字母是否<strong>早于</strong>第二字母？例如 AC 问「A 在 C 之前吗？」不要求紧挨。</p>
    <p class="code">{' &nbsp; '.join(QUESTIONS)}</p>
    <p>答者查自己尚未划掉的每一行。<b>全是</b>答「+」；<b>全否</b>答「−」；<b>两种都有</b>答「?」。将答复写入电报簿。这封电报用掉一格电量，包括「?」。</p>
    <p>只有提问者划掉与确答相反的行。「?」不划行。答者保留自己的行；下一轮可重问同一电码。问题的选择、停顿、表情都不算线索。</p>
    <div class="note small"><b>先试一次。</b> 假如你只余 XYZ 和 YXZ。问 X 在 Y 前吗？两行不同，回「?」。问 X 在 Z 前吗？两行相同，回「+」。</div>
    <h2>封单复播</h2><p>每方仅余一行时可以说「可封单」，继续照常回答搭档。两方均可封单，或第 {c['budget']} 封已发，立即各自填好并遮住播出单，同时亮单，再读 04。只有两人各能证明并写对全序，才算复播成功。</p>
    ""","00 / 共读规则")


def role(c, index):
    r = c['roles'][index]
    words = initial(c)[index]
    rows = ''.join(f'<div class="line"><span class="box"></span><span class="rowid">{i:02}</span><span class="word">{w}</span></div>'
                   for i,w in enumerate(words,1))
    focus = ' · '.join(r.get('focus',QUESTIONS))
    clues = ''.join(f'<div class="clue"><strong>0{i}</strong><span>{h(cl["text"])}</span></div>' for i,cl in enumerate(r['clues'],1))
    return block(c,'私密 · 仅本人可看',r['place'],f"""
    <p class="intro">{h(r['memo'])}</p>
    <div class="band"><b>{h(r['name'])} / 专属档案</b><span>{'奇数' if index==0 else '偶数'}封由你提问</span></div>
    {cylinders(c)}<h2>留在你手上的证词</h2>{clues}
    <h2>可行播出单</h2><p class="small">这里列全了符合你证词的 {len(words)} 种顺序，从左到右是第 1 至 5 筒。每次收到确答，在方框打叉排除不合的行。「?」保持原样。</p>
    <div class="ledger">{rows}</div>
    <div class="note small"><b>轮到你回答时</b>，逐行读两字母的前后。只看留下的行。全部相同才发「+」或「−」。轮到你问时，找一组在你余行里有两种先后的字母。</div>
    <p class="small"><b>可选参考频点　<span class="code">{focus}</span></b><br>需要引导时，只在这些码中选本方余行仍有分歧的一题。同样合适可任选；都已确定则任选一个。每封仍须照常求证与记账。</p>
    <h2>我的播出单</h2>{tiles()}<p class="small">交单时我还剩 ______ 行。填好遮住，等搭档一起亮单。</p>
    """,f"0{index+1} / {r['name']}私密档案")


def log(c):
    names = [h(r['name']) for r in c['roles']]
    rows = ''.join(f'<tr><td class="num">{i+1:02}</td><td>{names[i%2]}</td><td></td><td></td></tr>'
                   for i in range(c['budget']))
    return block(c, '共用 · 桌面中央', '电报收发簿', f"""
    <p class="intro">一问一答算一封。提问者念电码，答者只回一个符号。写下本轮记录，再交换话筒。</p>
    <div class="band"><b>可用电码 / 前者是否早于后者</b><span>{c['budget']} 格电量</span></div>
    {cylinders(c)}<p class="code spacer">{' &nbsp; '.join(QUESTIONS)}</p>
    <div class="note"><b>+ 全是</b>　　<b>− 全否</b>　　<b>? 两种都有</b><br><span class="small">「?」也占一格。收到确答后，只有发问的一方划行。</span></div>
    <h2>发送记录</h2><table class="write"><tr><th>封次</th><th>提问者</th><th>电码（如 AC）</th><th>回电（+ / − / ?）</th></tr>{rows}</table>
    <h2>末次播报</h2><p>两人都只余一行，可提前封单。电量归零时仍须封单。各自在私密纸上登记余行数和五个字母，亮单后翻开结算纸。</p>
    <p class="form">实发 ______ 封　　结果　□ 复播成功　　□ 封存</p>
    ""","03 / 共用行动记录")


def ending(c):
    a,b = initial(c)
    word, = set(a) & set(b)
    name_order = ' → '.join(h(c['cylinders'][k]) for k in word)
    return block(c, '密封 · 亮单后查阅', '封存的原带',f"""
    <p class="intro">两份播出单都已写好并亮出，才核对下面的修复记录。</p>
    <div class="band"><b>原带校对</b><span>五段 / 完整</span></div>
    <p class="answer code">{' '.join(word)}</p><p>{name_order}</p>
    <div class="note intro">{h(c['ending'])}</div>
    <h2>复播成功</h2><p>在电量用尽前或最后一封用完时，两方都只余一行，而且各自播出单都与原带相同。在电报簿的「复播成功」框打勾。</p>
    <h2>封存</h2><p>任一方仍有多行、顺序有误或消耗超过 {c['budget']} 封，勾「封存」。可以交换角色纸，一同找出第一封没有排除任何行的电报。05 演练局记录了一条能走通的线路。</p>
    <h2>手工验带</h2><p>把两张清单摊开。{h(c['roles'][0]['name'])}有 {len(a)} 行，{h(c['roles'][1]['name'])}有 {len(b)} 行。逐行对照，只有上面的五字码同时出现。任何一位值班员独自开播都有别的方案。</p>
    ""","04 / 封单后才揭晓")


def walkthrough(c, record):
    turns, _, result = replay(c, record)
    if result != '复播成功':
        raise ValueError('演练局必须是已复播成功的完整记录：请核对电量内的回电、两方唯一余行与两张正确播出单。')
    a,b = initial(c)
    names = [h(r['name']) for r in c['roles']]
    rows = ''.join(f'<tr><td>{i+1}</td><td>{names[i%2]}</td><td class="code">{t.question}</td><td>{t.reply}</td><td>{t.counts[0]} / {t.counts[1]}</td></tr>'
                   for i,t in enumerate(turns))
    return block(c, '剧透 · 局后演练', '重放这一夜', f"""
    <p class="intro">把两张角色纸放到手边。按下表逐封发报，每读一行就实际划掉不可能的行，用末栏核对余量。</p>
    <div class="band"><b>起始余行 {len(a)} / {len(b)}</b><span>顺序为{names[0]} / {names[1]}</span></div>
    <table class="write"><tr><th>封</th><th>提问者</th><th>电码</th><th>回电</th><th>各自余行</th></tr>{rows}</table>
    <h2>读一封回电</h2><p>回电描写的是答者手中所有余行。轮次一换，同一问题可能收到不同的答案。两方使用同一套电码，却各有不同的证据。</p>
    <h2>最后的两份播出单</h2><p class="answer code">{h(record['ballots'][0])}　/　{h(record['ballots'][1])}</p>
    <div class="note"><b>{result}</b>　共用 {len(turns)} / {c['budget']} 封。每一方都能用自己纸上留下的唯一一行作证。</div>
    ""","05 / 完整演练记录")


def render(case, record, dest, chromium=None):
    pages = [('00-rules', rules(case)),('01-west',role(case,0)),('02-east',role(case,1)),
             ('03-log',log(case)),('04-sealed',ending(case)),('05-walkthrough',walkthrough(case,record))]
    import fitz
    from playwright.sync_api import sync_playwright
    dest.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest) as tmp, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=chromium or which('chromium'),args=['--no-sandbox'])
        page = browser.new_page()
        for name,html in pages:
            page.set_content(html)
            page.emulate_media(media='print')
            page.evaluate('document.fonts.ready')
            overflow = page.evaluate("""() => { const s=document.querySelector('.sheet');
            const last=s.querySelector('footer').previousElementSibling;
            return last.getBoundingClientRect().bottom>s.querySelector('footer').getBoundingClientRect().top-4; }""")
            if overflow:
                raise ValueError(f'{name} 超出纸张版心')
            pdf = page.pdf(prefer_css_page_size=True,print_background=True)
            with fitz.open(stream=pdf,filetype='pdf') as document:
                if len(document) != 1:
                    raise ValueError(f'{name} 必须在一页之内')
                document.ez_save(Path(tmp)/(name+'.pdf'))
        browser.close()
        for name,_ in pages:
            (Path(tmp)/(name+'.pdf')).replace(dest/(name+'.pdf'))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description='重新排印五段蜡筒纸本游戏')
    p.add_argument('--case',type=Path,default=DEFAULT)
    p.add_argument('--out',type=Path)
    p.add_argument('--record',type=Path)
    p.add_argument('--chromium',help='Chromium 可执行文件')
    args = p.parse_args()
    try:
        case = load_case(args.case)
        record = read_json(args.record or BASE/'demo'/(case['id']+'.json'))
        render(case, record, args.out or BASE/'print'/case['id'],args.chromium)
    except (ValueError,OSError) as exc:
        p.exit(2,f'排印失败：{exc}\n')
