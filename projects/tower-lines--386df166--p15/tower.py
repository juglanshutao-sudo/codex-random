"""Tower Lines • compile a plain method into a checkable rehearsal score."""
import argparse
import json
import re
import sys
from html import escape

BELLS = "1234567890ET"
MAX_ROWS = 100_000


def change(stage, token):
    if token in ("X", "-"):
        if stage % 2:
            raise ValueError("a cross needs an even stage")
        return "x", tuple(i ^ 1 for i in range(stage))
    places = [BELLS.index(c) + 1 for c in token]
    if max(places) > stage:
        raise ValueError(f"place {token} exceeds stage {stage}")
    if places != sorted(set(places)):
        raise ValueError(f"places must be distinct and ascending in {token}")
    if places[0] % 2 == 0:
        places.insert(0, 1)
    if (stage - places[-1]) % 2:
        places.append(stage)
    fixed = set(places)
    order = list(range(stage))
    i = 0
    while i < stage:
        if i + 1 in fixed:
            i += 1
        elif i + 1 == stage or i + 2 in fixed:
            raise ValueError(f"unpaired internal place in {token}")
        else:
            order[i], order[i+1] = i+1, i
            i += 2
    return "".join(BELLS[p-1] for p in places), tuple(order)


def parse(stage, notation):
    sides = notation.strip().upper().split(",")
    if len(sides) > 2:
        raise ValueError("use at most one symmetry comma")
    result = []
    for side in sides:
        if not re.fullmatch(r"[1-9ET0X-]+(?:\.[1-9ET0X-]+)*", side):
            raise ValueError("invalid or empty notation token")
        tokens = re.findall(r"[X-]|[1-9ET0]+", side)
        changes = [change(stage, token) for token in tokens]
        result.extend(changes)
        if len(sides) == 2:
            result.extend(reversed(changes[:-1]))
    return result


def read_calls(stage, leads, instructions):
    if instructions and leads is None:
        raise ValueError("called touches need an explicit --leads count")
    result = {}
    for instruction in instructions:
        match = re.fullmatch(r"([1-9][0-9]*):([1-9ET0]+|[X-])", instruction.upper())
        if not match:
            raise ValueError(f"expected LEAD:CHANGE for call {instruction!r}")
        lead = int(match[1])
        if lead > leads or lead in result:
            raise ValueError(f"call lead {lead} is outside the section or already assigned")
        result[lead] = change(stage, match[2])
    return result


def compile_score(stage, notation, bell, title, leads, instructions=()):
    if not 2 <= stage <= len(BELLS) or not 1 <= bell <= stage:
        raise ValueError("stage must be 2–12 and bell must be 1–stage")
    if leads is not None and leads < 1:
        raise ValueError("lead count must be positive")
    if len(notation) > 4096:
        raise ValueError("notation exceeds 4096 characters")
    changes = parse(stage, notation)
    calls = read_calls(stage, leads, instructions)
    rounds = BELLS[:stage]
    rows = [rounds]
    count = 0
    while True:
        if len(rows)-1 + len(changes) > MAX_ROWS:
            raise ValueError(f"score exceeds {MAX_ROWS} changes; select fewer leads")
        for offset, (_, order) in enumerate(changes, 1):
            if offset == len(changes) and count + 1 in calls:
                order = calls[count+1][1]
            rows.append("".join(rows[-1][i] for i in order))
        count += 1
        if count == leads or (leads is None and rows[-1] == rounds):
            break
    seen = {}
    repeat = None
    for i, row in enumerate(rows):
        if i == len(rows)-1 and row == rounds:
            continue
        if row in seen:
            repeat = {"row": row, "first": seen[row], "again": i}
            break
        seen[row] = i
    return {"title":title, "stage":stage, "notation":notation, "bell":bell,
            "expanded":[name for name,_ in changes], "leads":count,
            "closed":rows[-1] == rounds, "first_repeat":repeat, "rows":rows,
            "calls":{n:name for n,(name,_) in calls.items()}}


def arriving_change(score, index):
    if not index:
        return "–"
    changes = score["expanded"]
    lead, offset = divmod(index-1, len(changes))
    if offset == len(changes)-1 and lead+1 in score["calls"]:
        return score["calls"][lead+1]
    return changes[offset]


def status(score):
    witness = score["first_repeat"]
    if witness:
        return f"FALSE · {witness['row']} at changes {witness['first']} and {witness['again']}"
    return "TRUE · returns to rounds" if score["closed"] else "TRUE · open section"


def print_rows(score):
    changes = score["expanded"]
    print(score["title"])
    print(f"{score['stage']} bells · {score['leads']} leads · {len(score['rows'])-1} changes")
    print(status(score))
    print("No.     Lead  PN      Row           Place of bell", score["bell"])
    for i, row in enumerate(score["rows"]):
        pn = arriving_change(score, i)
        lead = (i-1)//len(changes)+1 if i else 0
        place = row.index(BELLS[score["bell"]-1]) + 1
        print(f"{i:>6}  {lead:>4}  {pn:<6}  {row:<12}  {place:>2}")


def panel(score, lead, start, end):
    rows = score["rows"]
    seq = score["expanded"]
    pn_width = max(map(len, [*seq, *score["calls"].values()])) * 7
    grid_width = min(170, 295 - pn_width - 12 - 52)
    sp = grid_width / (score["stage"] - 1)
    bell = BELLS[score["bell"]-1]
    y = lambda n: 46 + (n - start) * 21
    x = lambda i: 52 + i * sp
    points = " ".join(f"{x(rows[n].index(bell)):.2f},{y(n)}" for n in range(start,end+1))
    svg = [f'<svg viewBox="0 0 300 {y(end)+20}" role="img" aria-label="Lead {lead}, changes {start} to {end}, bell {score["bell"]}">',
           '<text class="k" x="2" y="14">ROW</text><text class="k" x="52" y="14">STRIKING ORDER</text><text class="k" x="295" text-anchor="end" y="14">PN</text>',
           f'<path d="M0 24H295" class="rule"/><polyline class="line" points="{points}"/>']
    for n in range(start,end+1):
        row = rows[n]
        svg.append(f'<text class="meta" x="2" y="{y(n)+4}">{n}</text>')
        for i, symbol in enumerate(row):
            css = 'active' if symbol == bell else 'num'
            svg.append(f'<text x="{x(i):.2f}" y="{y(n)+4}" text-anchor="middle" class="{css}">{symbol}</text>')
        pn = arriving_change(score, n)
        svg.append(f'<text class="meta" x="295" text-anchor="end" y="{y(n)+4}">{pn}</text>')
    svg.append('</svg>')
    start_of_lead = (lead - 1) * len(seq)
    entry = rows[start_of_lead].index(bell) + 1
    exit_place = rows[start_of_lead+len(seq)].index(bell) + 1
    ending = "Call " + score["calls"][lead] if lead in score["calls"] else "Plain"
    return (f'<article><h2>Lead {lead:02}</h2><p class="range">Changes {start}–{end}</p>'
            f'<p class="cue">{ending} &nbsp;·&nbsp; place bell {entry} → {exit_place}</p>'
            + ''.join(svg) + '</article>')


def print_sheet(score):
    size = len(score["expanded"])
    panels = [panel(score, lead+1, lead*size+offset, lead*size+min(offset+18,size))
              for lead in range(score["leads"]) for offset in range(0,size,18)]
    title = escape(score["title"])
    count = len(score["rows"])-1
    print(f'<!doctype html><html lang="en"><meta charset="utf-8"><title>{title} · Tower Lines</title>')
    print("""<style>
*{box-sizing:border-box}body{margin:0;background:#dfdfd7;color:#1c292e;font:15px Arial,sans-serif}
main{max-width:1120px;background:#fffdf6;margin:24px auto;padding:35px 40px 26px;box-shadow:0 3px 15px #aaa}
.top,footer,.details{display:flex;justify-content:space-between;gap:16px}.top,.key,.k{letter-spacing:.12em;font-weight:bold}
.top{font-size:12px;color:#255a7b;border-bottom:2px solid #1c292e;padding-bottom:12px}
h1{font:normal 46px Georgia,serif;margin:14px 0 6px;overflow-wrap:anywhere}p{margin:5px 0}
.details{border-bottom:1px solid #9da5a5;padding-bottom:13px;align-items:end}.key{font-size:12px;color:#125182}
section{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:25px;margin-top:18px}
h2{font:normal 24px Georgia,serif;margin:0}.range,footer{font-size:12px;color:#455751}
.range{margin:1px 0 3px}.cue{margin:0 0 9px;font-size:12px;color:#175b75}svg{display:block;width:100%;height:auto}.k{font:9px Arial,sans-serif;fill:#425457}.rule{stroke:#a5afa9}
.num,.active{font:13px monospace;fill:#435254}.active{fill:#004c80;stroke:#fffdf6;stroke-width:3;paint-order:stroke;font-weight:bold}
.meta{font:11px monospace;fill:#49595d}.line{fill:none;stroke:#4787aa;stroke-width:2.7;stroke-linejoin:round}
footer{border-top:1px solid #adb8b3;margin-top:20px;padding-top:10px}
@media(max-width:700px){main{margin:8px;padding:18px}section{grid-template-columns:1fr}h1{font-size:33px}}
@page{size:A4 landscape;margin:8mm}@media print{body{background:white}main{box-shadow:none;margin:0;max-width:none;padding:0;break-after:page}
main:last-child{break-after:auto}section{grid-template-columns:repeat(3,minmax(0,1fr))}article{break-inside:avoid}*{print-color-adjust:exact}}
</style>""")
    for first in range(0,len(panels),3):
        print(f'<main><div class="top"><span>TOWER LINES &nbsp; / &nbsp; METHOD SHEET</span><span>{first//3+1} / {(len(panels)+2)//3}</span></div>')
        print(f'<h1>{title}</h1><div class="details"><div>{score["stage"]} bells &nbsp;·&nbsp; {score["leads"]} leads &nbsp;·&nbsp; {count} changes</div>'
              f'<div class="key">Bell {score["bell"]} &nbsp; / &nbsp; BLUE LINE</div></div>')
        print('<section>'+''.join(panels[first:first+3])+'</section>')
        print(f'<footer><span>{status(score)}</span><span>PN gives the change arriving at each row.</span></footer></main>')
    print('</html>')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage',type=int,help='number of bells, 2–12')
    parser.add_argument('notation',help='literal lead or comma-separated palindromic sections')
    parser.add_argument('--title',default='Untitled method',help='heading on the score')
    parser.add_argument('--bell',type=int,default=2,help='bell to trace (1–stage)')
    parser.add_argument('--leads',type=int,help='stop after this many leads (default: whole plain course)')
    parser.add_argument('--call',action='append',default=[],metavar='LEAD:CHANGE',
                        help='replace the last change of this lead; repeat for further calls')
    parser.add_argument('--format',choices=['text','json','html'],default='text')
    args = parser.parse_args()
    try:
        score = compile_score(args.stage,args.notation,args.bell,args.title,args.leads,args.call)
    except ValueError as err:
        parser.error(str(err))
    if args.format == "text":
        print_rows(score)
    elif args.format == "json":
        print(json.dumps(score,ensure_ascii=False,indent=2))
    else:
        print_sheet(score)


if __name__ == '__main__':
    main()
