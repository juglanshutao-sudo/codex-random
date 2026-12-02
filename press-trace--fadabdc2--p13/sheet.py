"""Self-contained A4 vector score plates. A page has up to eight route keys."""
from html import escape
from math import ceil, floor, hypot, log10
from textwrap import wrap

from blocking import tracks
from calls import display_witness, exact_decimal


INK = "#182e34"
MUTED = "#486369"
PAPER = "#fcfbf6"
GRID = "#d7e1da"
RED = "#a63927"
GREEN = "#256856"
COLORS = ["#285e68", "#a24c27", "#486b39", "#704c78", "#3e5991", "#916523", "#813d4f", "#286f66"]


def num(n):
    return exact_decimal(str(n)) if isinstance(n, float) else exact_decimal(n)


def txt(x, y, value, size=18, fill=INK, bold=False, anchor="start", serif=False):
    family = "Georgia,serif" if serif else "DejaVu Sans,sans-serif"
    return (f'<text x="{x:.3f}" y="{y:.3f}" font-family="{family}" font-size="{size}" '
            f'font-weight="{700 if bold else 400}" text-anchor="{anchor}" fill="{fill}">{escape(str(value))}</text>')


def rect(x, y, w, h, color, stroke="none"):
    return f'<rect x="{x:.3f}" y="{y:.3f}" width="{w:.3f}" height="{h:.3f}" fill="{color}" stroke="{stroke}"/>'


def line(x1, y1, x2, y2, color, width=1, extra=""):
    return f'<line x1="{x1:.3f}" y1="{y1:.3f}" x2="{x2:.3f}" y2="{y2:.3f}" stroke="{color}" stroke-width="{width}" {extra}/>'


def circle(x, y, r, color, stroke, width=1):
    return f'<circle cx="{x:.3f}" cy="{y:.3f}" r="{r}" fill="{color}" stroke="{stroke}" stroke-width="{width}"/>'


def grid_unit(target):
    base = 10**floor(log10(target))
    return next(i * base for i in (1, 2, 5, 10) if i * base >= target)


def plate(score, idx, report, group, page, total):
    start, end = score.pictures[idx:idx+2]
    routes = tracks(start, end)
    selected = score.cast[group*8:(group+1)*8]
    sw, sh = map(float, score.stage)
    scale = min(645 / sw, 360 / sh)
    w, h = sw*scale, sh*scale
    left, bottom = 365-w/2, 410+h/2
    def project(p):
        return left+float(p[0])*scale, bottom-float(p[1])*scale

    worst = report["pairs"][0]
    warn = worst["below"]
    status = RED if warn else GREEN
    stage = [f'<svg xmlns="http://www.w3.org/2000/svg" width="297mm" height="210mm" viewBox="0 0 1120 792" role="img">',
             f'<title>{escape(score.title)} — {escape(start.name)} to {escape(end.name)}</title>',
             rect(0,0,1120,792,PAPER), rect(0,0,1120,10,INK),
             txt(42,54,"PRESS TRACE   /   BLOCKING SCORE",16,MUTED,True),
             txt(1076,54,f"COUNTS  {num(start.count)} — {num(end.count)}",17,INK,True,"end"),
             txt(40,105,score.title,min(43,1300/max(1,len(score.title))),INK,False,serif=True),
             txt(42,141,f"{start.name}   →   {end.name}",min(22,1470/(len(start.name)+len(end.name)+5)),MUTED),
             line(42,163,1076,163,INK), txt(42,194,"TRAVEL   /   AUDIENCE VIEW",14,MUTED,True),
             txt(688,194,f"{num(sw)} × {num(sh)} m",15,MUTED,False,"end"),rect(left,bottom-h,w,h,"#f0f4eb",MUTED)]
    step = grid_unit(max(sw, sh)/10)
    for axis, size in enumerate((sw, sh)):
        for i in range(1,ceil(size/step)):
            x, y = project((i*step, i*step))
            stage.append(line(x,bottom,x,bottom-h,GRID) if axis == 0 else line(left,y,left+w,y,GRID))
    stage += [line(left,bottom,left+w,bottom,INK,3),
              txt(365,625,f"AUDIENCE    •    Grid {num(step)} m",15,MUTED,True,"middle"),
              line(719,183,719,642,GRID)]
    # Draw all paths before markers so an overlapping path cannot erase a landing.
    sparse_marks = sum(len(routes[n])-2 for n in selected) <= 3
    for name in selected:
        color = COLORS[score.cast.index(name)%8]
        points = [project(p) for _,p in routes[name]]
        for (x,y),(xx,yy) in zip(points,points[1:]):
            stage.append(line(x,y,xx,yy,color,2.8))
            dx,dy = xx-x,yy-y
            dist = hypot(dx,dy)
            if dist > 24:
                ax,ay = x+.62*dx,y+.62*dy
                ux,uy = dx/dist,dy/dist
                stage += [line(ax,ay,ax-8*ux-4*uy,ay-8*uy+4*ux,color,2.5),
                          line(ax,ay,ax-8*ux+4*uy,ay-8*uy-4*ux,color,2.5)]
        for (x,y),(when,_) in zip(points[1:-1],routes[name][1:-1]):
            stage.append(rect(x-3,y-3,6,6,PAPER,color))
            if sparse_marks:
                value = f"{score.cast.index(name)+1} @ {num(when)}"
                # Keep the annotation inside the map column even at the right edge.
                ax = x+7 if x < 510 else x-7
                stage.append(txt(ax,y-8,value,13,color,True,"start" if x < 510 else "end"))
    for name in selected:
        slot = score.cast.index(name)
        color = COLORS[slot%8]
        stage.append(circle(*project(routes[name][0][1]),13,"none",color,1.8))
    for name in selected:
        slot = score.cast.index(name)
        color = COLORS[slot%8]
        x,y = project(routes[name][-1][1])
        stage += [circle(x,y,10,color,PAPER,1.3),txt(x,y+4,str(slot+1),11,"white",True,"middle")]
    if warn:
        a,b = map(project,worst["positions_m"])
        stage.append(line(*a,*b,RED,2,'stroke-dasharray="4 3"'))
        for x,y in {a,b}:
            stage.append(circle(x,y,16,"none",RED,2.3))
    stage += [txt(745,194,"ARRIVAL MARKS",15,MUTED,True),
              txt(1076,194,"x, y  /  metres",14,MUTED,False,"end")]
    for i,name in enumerate(selected):
        slot = score.cast.index(name)
        y = 231+i*34
        xval,yval = end.positions[name]
        stage += [circle(757,y-5,10,COLORS[slot%8],"none"),
                  txt(757,y-1,str(slot+1),11,"white",True,"middle"),
                  txt(777,y,name,min(17,275/max(1,len(name))),INK),
                  txt(1076,y,f"{num(xval)}, {num(yval)}",16,MUTED,False,"end")]
    stage += [line(746,501,1076,501,GRID),
              txt(746,528,"CLOSEST PAIR   /   FULL CAST",14,status,True),
              txt(746,565,f"{worst['distance_m']:.3f} m",34,status,True),
              txt(746,590," + ".join(worst["pair"]), min(17,490/(len(" + ".join(worst["pair"]))+1)),INK,True),
              txt(746,614,f"Count {display_witness(worst['exact_count'], start.count, end.count)}",15,INK),
              txt(746,637,f"{report['below_pairs']} pair(s) below {num(score.clearance)} m",14,MUTED),
              line(42,655,1076,655,INK),txt(42,683,"CALL",14,MUTED,True)]
    for i,row in enumerate(wrap(start.note or f"Travel into {end.name}.",width=85)[:3]):
        stage.append(txt(112,683+i*20,row,16,INK))
    stage += [line(42,744,1076,744,GRID),txt(42,771,"Open ring = start    •    Number = landing    •    Square = timed waypoint    •    Red ring = closest alert",14,MUTED),
              txt(1076,771,f"{page} / {total}",14,INK,True,"end"),"</svg>"]
    return "".join(stage)


CALL_ROWS = 12


def call_plate(score, name, rows, part, parts, page, total):
    title = score.title
    seq = score.cast.index(name) + 1
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="297mm" height="210mm" viewBox="0 0 1120 792" role="img">',
         f"<title>{escape(name)} — {escape(title)} — route calls</title>",
         rect(0,0,1120,792,PAPER), rect(0,0,1120,10,INK),
         txt(42,53,"PRESS TRACE   /   PERFORMER CALLS",16,MUTED,True),
         txt(1076,53,f"CAST {seq:02d}    ·    CARD {part} / {parts}",16,INK,True,"end"),
         txt(42,107,name,42,INK,False,serif=True),
         txt(42,143,title,min(20,1200/len(title)),MUTED),line(42,163,1076,163,INK),
         txt(42,195,"Approach each mark on the written count. Left and right follow the audience’s view.",17),
         txt(42,223,"Waymarks belong to the picture you are traveling toward. Pace is metres per count on the incoming segment.",15,MUTED),
         rect(42,252,1034,38,INK)]
    for x,title in ((52,"COUNT"),(205,"CUE / PICTURE"),(523,"x  (m)"),(677,"y  (m)"),(823,"TRAVEL"),(994,"PACE")):
        s.append(txt(x,277,title,14,"white",True))
    for i, r in enumerate(rows):
        y = 316+i*34
        if i%2 == 0:
            s.append(rect(42,y-24,1034,34,"#eef2eb"))
        cue = f"{r['cue']} · {r['picture']}"
        pace = r["metres_per_count"]
        pace_text = "—" if pace is None else format(pace,".3g")
        for x, value, width in ((52,r["count"],145),(205,cue,305),(523,r["x_m"],145),
                                (677,r["y_m"],137),(823,r["travel"],159),(994,pace_text,78)):
            size = min(16,width/(max(len(value),1)*.7))
            s.append(txt(x,y,value,size,INK,x==52))
    s += [line(42,732,1076,732,GRID),
          txt(42,760,"Stage origin (0, 0) is the audience-view lower left. Increasing y goes upstage.",15,MUTED),
          txt(1076,760,f"{page} / {total}",15,INK,True,"end"),"</svg>"]
    return "".join(s)
