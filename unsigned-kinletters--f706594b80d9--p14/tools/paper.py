"""Build the self-contained Chinese field edition with original specimen line art."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from kin import ATLAS, Family, endpoint, full_word, parcel_labels
from tools.oracle import evaluate

CH = ATLAS["chapters"]
SOL = evaluate()
FOLIOS = 9
EDITION = ROOT / "editions" / "letters.html"
ART = [
    '<g transform="rotate(-16 90 40)"><path d="M12 46 Q28 27 80 25 L153 21 Q142 32 155 41 L80 47 Q35 54 12 46Z"/><path d="M14 45 Q62 33 123 30 L105 37 Q58 44 14 45ZM73 34L104 31L98 35L70 39Z"/><path d="M119 26l9 17m-5-18l9 17m-5-18l9 17m-5-18l9 17" stroke="#9b392b"/><path d="M139 38q28 23 7 30q-11 5-13-4q1-8 10-4" /></g>',
    '<g transform="rotate(-9 85 42)"><path d="M9 47L55 17L118 36L74 68Z" fill="#d7dfcd"/><path d="M64 48L110 18L164 35L123 65Z" fill="#b1c3b6"/><path d="M17 47L56 23L106 37M72 48L110 24L153 36" stroke-dasharray="3 3"/><path d="M73 68l-3 5m9-8l-3 5m9-9l-2 6m9-11l-2 6m9-11l-2 5M125 64l-2 5m8-9l-2 5m8-10l-2 5m8-10l-2 5" /><path d="M33 35l58 16m-53-20l59 16" stroke="#9b392b"/></g>',
    '<g transform="rotate(-17 88 43)"><path d="M55 40c-4-15-14-23-27-21C6 22 4 52 22 60c15 7 30-1 33-14h70v6h8v10h13V47h9V35h-31v5Z" fill="#d4d6b9"/><path d="M39 30c-8-8-24 0-23 11s15 18 23 7c4-6 4-12 0-18Z"/><path d="M58 43h67m9 7h9M27 22l10 1" stroke="#9b392b"/></g>'
]


def specimen(i):
    return f'<div class="specimen"><svg aria-hidden="true" viewBox="0 0 175 80" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">{ART[i]}</svg><small>{CH[i]["object"]}</small></div>'


def sheet(n, label, content):
    return f'<section class="sheet"><header><span class="mast"><i class="mark"></i>没有署名的家书</span><span>苇渡邮务所　／　{label}</span></header>{content}<div class="foot"><span>苇渡失名信箱　·　纸上推理本</span><span class="folio">{n:02} / {FOLIOS:02}</span></div></section>'


def heading(title,aside=""):
    return f'<div class="sectionhead"><h2>{title}</h2><span>{aside}</span></div>'


def pedigree(rows):
    root = next(r for r in rows if r[2] is None)
    branches = []
    def person(r):
        return f'{r[0]}<small class="year">{r[1]}</small>'
    for row in rows:
        if row[2] == root[0]:
            kids = "".join(f'<span class="kid">{person(k)}</span>' for k in rows if k[2]==row[0])
            branches.append(f'<div class="branch"><strong>{person(row)}</strong><div class="kids">{kids}</div></div>')
    family=Family(rows)
    lower="".join(f'<div class="descendant">{r[2]}的孩子　<span>{person(r)}</span></div>' for r in rows if len(family.lineage(r[0]))>3)
    return f'<div class="ped"><div class="root">{person(root)}</div><div class="pedgrid">{"".join(branches)}</div>{lower}</div>'



def cards(rows):
    return '<div class="letters">'+''.join(f'<div class="card"><span class="pair">{a} → {b}</span><i class="term">{t}</i><span class="words">{s}</span></div>' for a,b,t,s in rows)+'</div>'


def teaching(i, c):
    first = f'<div class="hero"><div><div class="kicker">第 {i+1} 封　·　{c["focus"]}</div><h1>{c["title"]}</h1><p>{c["opening"]}</p></div>{specimen(i)}</div>'
    chart = heading("苇汊生年簿","上为亲长　／　下为孩子　／　数字为出生年") + pedigree(ATLAS["training"])
    mails = heading("已拆家书","从写信人读向收信人") + cards(c["letters"])
    rules = heading("辨认词义") + f'<div class="note">{c["scope"]}</div><div class="rules">' + ''.join(
        f'<div class="rule"><b><i class="tag">{tag}</i>{title}</b><p>{explain}</p></div>' for tag,(_,title,explain) in zip("AB",c["options"]))+'</div>'
    menu = heading("用邮票问一封回信","每章限两次　／　请先选后拆")
    menu += '<div class="actions"><div class="asks">'+''.join(f'□　{i+1}–{n}　问{a}如何称呼{b}<br>' for n,(a,b,*_) in enumerate(c["queries"],1))+'</div>'
    menu += '<div class="stamps"><div class="stamp">I<small>回邮</small></div><div class="stamp">II<small>回邮</small></div></div></div>'
    menu += '<div class="instruction">每问一次划掉一枚邮票，到第 7 页只读对应回条。能用回信排除一种解释时，圈出 A 或 B，翻页投递。用尽邮票仍有歧义，可重开本章。</div>'
    return first + "".join('<section class="block">'+part+'</section>' for part in (chart,mails,rules,menu))


def delivery(i,c):
    labels=parcel_labels(c)
    paired=len(labels)==2
    instruction="两封分交两人。先读两个信封上的不同称呼，再用钥匙收件人写给拓片收件人的那一笔，把两人配成一对。" if paired else "这是一户新家人。辨认笔迹后，把残字放回写信人的位置，挑出收件人。"
    head=f'<div class="pagehead"><div class="kicker">第 {i+1} 封　·　待投递</div><h1>寄往{c["destination"]}</h1><p>{instruction}</p></div>'
    slips="".join(f'<div class="card"><span class="pair">{endpoint(w,labels)} → {endpoint(r,labels)}</span><i class="term">{word}</i><span class="words">{prose}</span></div>' for w,r,f,word,prose in c["fragments"])
    head+=f'<div class="envelope"><h2>{c["object"]}</h2>{slips}</div>'
    chart=heading(c["destination"]+"生年簿","全户的姓名都在簿内。写信人不称呼自己。")+pedigree(c["family"])
    head+='<section class="block">'+chart+'</section>'+heading("投递记录")
    if paired:
        head+='<p class="note">分别划下符合第一、第二道残字的人，再连出符合第三道残字的一对。</p>'
        head+='<div class="choicegrid">'+''.join('<div><b>'+label+'</b><div class="choices">'+' '.join('<span>□ '+r[0]+'</span>' for r in c["family"])+'</div></div>' for label in labels.values())+'</div>'
    else:
        head+='<div class="poss">'+' '.join('□ '+r[0] for r in c["family"])+'</div>'
    head+=''.join(f'<div class="write"><b>{obj}交给　</b><span class="writeline"></span></div>' for obj in labels.values())
    head+='<div class="write"><b>定案的词与亲属路径　</b><span class="writeline"></span></div>'
    head+=f'<p class="extra">可重读各章已圈出的规则。写下理由后，用一张白纸遮住第 8 页的其他回执，只核验第 {i+1} 封。退信时可订正再投。三包妥投后再翻第 9 页。</p>'
    return head


def replies():
    out='<div class="pagehead"><div class="kicker">附件　·　仅按编号拆阅</div><h1>回邮袋</h1><p>电子版点击一行展开。纸上先用不透明纸挡住右栏，按所选编号逐行露出。两人玩时，可由邮差持本页，读出指定回信。</p></div>'
    for i,c in enumerate(CH,1):
        out += '<div class="block">'+heading(c["title"],f"第 {i} 封")
        for j,(a,b,t,s) in enumerate(c["queries"],1):
            reply=f'<span class="term">{t}</span>　{s}'
            out+=f'<div class="answerrow"><b>{i}–{j}　{a} → {b}</b><div><details><summary>拆回信</summary><div class="inside">{reply}</div></details><div class="printanswer">{reply}</div></div></div>'
        out += '</div>'
    return out


def answers():
    out='<div class="pagehead"><div class="kicker">附件　·　投递后核验</div><h1>签收回执</h1><p>按章核对。若词义有误，重读对应判别回条。若收件人有误，沿信封所列写信人的家谱重投。</p></div>'
    for i,(c,sol) in enumerate(zip(CH,SOL)):
        opts=c["options"]
        true=sol["surviving"]
        tag="AB"[next(j for j,o in enumerate(opts) if o[0]==true)]
        wrong=next(o[0] for o in opts if o[0]!=true)
        a,b,t,_=c["queries"][sol["critical_query"]-1]
        counter=Family(ATLAS["training"]).word(a,b,wrong)
        out+='<div class="block">'+heading(c["title"],f"第 {i+1} 封")
        sign="、".join(f"{parcel}交给{name}" for parcel,name in zip(c["parcels"],sol["destination"]))
        out+=f'<div class="receipt"><b>词簿 {tag}　／　{sign}</b><br>回条 {i+1}–{sol["critical_query"]} 中，{a}对{b}写的是 {t}。另一种解释会写成 {counter}。</div><p>{c["receipt"]}</p></div>'
    return out


def ledger():
    out='<div class="pagehead"><div class="kicker">封底　·　三包均妥投后翻阅</div><h1>称呼复原簿</h1><p>两段合起来才是完整称呼。下列各行依次复原所有已拆家书、三封可选回信和投递信。</p></div><div class="tight">'
    axes=[x["surviving"] for x in SOL]
    for i,c in enumerate(CH):
        train=Family(ATLAS["training"])
        final=Family(c["family"])
        recipients=dict(zip(parcel_labels(c),SOL[i]["destination"]))
        out+='<div class="block">'+heading(c["title"],c["destination"]+'签收')
        for kind in ("letters","queries"):
            for a,b,t,_ in c[kind]:
                out+=f'<div class="ledgerline">{a} → {b}　<b>{full_word(train,a,b,axes)}</b>　·　曾留下 {t}</div>'
        for w,r,_,word,_ in c["fragments"]:
            w=recipients.get(w,w)
            recipient=recipients.get(r,r)
            path=' → '.join(final.path(w,recipient))
            out+=f'<div class="ledgerline">落款 {w} → {recipient}　<b>{full_word(final,w,recipient,axes)}</b>　·　{path}</div>'
        out+='</div>'
    return out+'</div>'


def build():
    pages=[]
    for i,c in enumerate(CH):
        pages.extend([sheet(2*i+1,"查信",teaching(i,c)),sheet(2*i+2,"投递",delivery(i,c))])
    pages += [sheet(7,"回邮",replies()),sheet(8,"回执",answers()),sheet(9,"复原",ledger())]
    css=Path(__file__).with_name("paper.css").read_text(encoding="utf-8")
    return '<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>没有署名的家书 · 纸上推理本</title><style>'+css+'</style><main>'+''.join(pages)+'</main></html>'


if __name__=="__main__":
    EDITION.write_text(build(),encoding="utf-8")
