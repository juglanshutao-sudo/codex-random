"""A paginated space-time score. L/R are separate positions within each prop lane."""
from xml.etree.ElementTree import Element, SubElement, tostring
from score import action, hand_at

COLORS = ("#006f78", "#a53f2a", "#524d99", "#346122", "#86530c", "#7e3672")


def add(parent, tag, **attrs):
    return SubElement(parent, tag, {key.replace("_", "-"): str(v) for key, v in attrs.items()})


def label(parent, x, y, value, size=12, **attrs):
    node = add(parent, "text", x=x, y=y, font_size=size, **attrs)
    node.text = str(value)
    return node


def diagram(score, start, beats, first):
    cols, dx, left = 12, 58, 72
    lanes = max(score.balls, 1)
    panel_h = 66 + 60 * lanes
    panels = (beats + cols - 1) // cols
    width = left + min(beats, cols) * dx + 34
    width = max(width, 540)
    total_h = 120 + panels * panel_h
    root = Element("svg", xmlns="http://www.w3.org/2000/svg", width=str(width),
                   height=str(total_h), viewBox=f"0 0 {width} {total_h}", role="img")
    add(root, "title").text = f"Siteswap {score.word} / beats {start} to {start+beats-1}"
    add(root, "desc").text = "One timeline per ball. R and L mark hands. A dashed segment means a two-beat hold."
    add(root, "rect", width="100%", height="100%", fill="#faf8f3")
    g = add(root, "g", font_family="sans-serif", fill="#202c2d")
    short = score.word if len(score.word) <= 18 else score.word[:18] + "…"
    label(g, 16, 35, f"Siteswap  {short}", 24, font_weight="bold")
    label(g, 16, 57, f"{score.balls} props   /   {'R' if first == '右' else 'L'} at beat 0   /   identity + hands repeat every {score.full_period} beats", 13)
    label(g, 16, 79, "R / L = hand     • = ready     dashed = hold     0 = empty beat", 12)
    defs = add(root, "defs")
    for page in range(panels):
        a = start + page * cols
        b = min(start + beats, a + cols)
        top = 100 + page * panel_h
        x = lambda t: left + (t - a) * dx
        label(g, 16, top + 9, "BEAT", 10)
        clip_id = f"window-{page}"
        clip = add(defs, "clipPath", id=clip_id)
        add(clip, "rect", x=left, y=top+27, width=x(b)-left, height=60*lanes)
        for t in range(a, b+1):
            add(g, "line", x1=x(t), x2=x(t), y1=top+14, y2=top+30+60*lanes, stroke="#d8d5cc")
            label(g, x(t), top+9, t, 12, text_anchor="middle")
            if score.hs[t % score.n] == 0:
                label(g, x(t), top+25, "0", 11, text_anchor="middle", fill="#715137")
        if not score.balls:
            label(g, 16, top+59, "Rest", 12)
        for index in range(score.balls):
            ball = chr(ord("A") + index)
            color = COLORS[index % len(COLORS)]
            y_r = top + 44 + 60 * index
            y_l = y_r + 24
            y = lambda t: y_r if hand_at(t, first) == "右" else y_l
            label(g, 16, y_r+17, ball, 21, font_weight="bold", fill=color)
            for name, pos in (("R", y_r), ("L", y_l)):
                label(g, left-12, pos+4, name, 11, text_anchor="end")
                add(g, "line", x1=left, x2=x(b), y1=pos, y2=pos, stroke="#dedbd2")
            paths = add(g, "g", clip_path=f"url(#{clip_id})")
            for t in range(a - max(score.hs), b):
                h = score.hs[t % score.n]
                if score.prop(t) != ball or t + h <= a:
                    continue
                end = t + h
                if h == 2:
                    d = f"M {x(t)} {y(t)} L {x(end)} {y(end)}"
                else:
                    bend = -18 if y(t) == y_r else 18
                    d = f"M {x(t)} {y(t)} Q {(x(t)+x(end))/2} {(y(t)+y(end))/2+bend} {x(end)} {y(end)}"
                arc = add(paths, "path", d=d, stroke=color, stroke_width=2.6, fill="none",
                          data_from=t, data_to=end, data_ball=ball, data_height=h)
                if h == 2:
                    arc.set("stroke-dasharray", "5 4")
            for t in range(a, b+1):
                if score.prop(t) == ball:
                    add(g, "circle", cx=x(t), cy=y(t), r=4.1, fill=color)
    return tostring(root, encoding="unicode") + "\n"


def focus_diagram(score, ball, start, count, first, rows):
    """A continuous chain, showing the hand at both ends of every selected segment."""
    end = start+count-1
    num_width = max(len(str(rows[0].time)), len(str(rows[-1].due)))
    beat_col = max(86, num_width*10+20)
    width, top, step = max(beat_col+570, 170+20*num_width), 158, 62
    height = top+len(rows)*step+48
    root = Element("svg", xmlns="http://www.w3.org/2000/svg", width=str(width),
                   height=str(height), viewBox=f"0 0 {width} {height}", role="img")
    add(root, "title").text = f"{score.word} / Ball {ball} / beats {start} to {end}"
    add(root, "desc").text = "Follow one ball down the left and right hand rails. The shaded band marks the practice window. Beats outside it show the full incoming and outgoing handoffs."
    add(root, "rect", width="100%", height="100%", fill="#faf8f3")
    g = add(root, "g", font_family="sans-serif", fill="#202c2d")
    color = COLORS[(ord(ball)-ord("A")) % len(COLORS)]
    short = score.word if score.n <= 27 else score.word[:27]+"…"
    label(g, 20, 31, f"单球 {ball}   /   {short}", 22, font_weight="bold")
    label(g, 20, 56, f"练习窗口 · 第 {start} 至 {end} 拍", 15)
    label(g, 20, 79, f"每 {score.ball_period(ball)} 拍，此球在同一谱相位回到同手。", 13)
    label(g, 20, 102, "沿线向下读。底色标出窗口，虚线表示持球。", 12)
    left, right = beat_col+64, beat_col+192
    action_x = right+54
    for x, title in [(20,"拍"),(left,"左手"),(right,"右手"),(action_x,"动作")]:
        label(g, x, 132, title, 11, text_anchor="middle" if x in (left,right) else "start")
    def y_at(beat):
        for i, row in enumerate(rows):
            if beat <= row.due:
                return top+(i+(beat-row.time)/row.height)*step
    y0, y1 = y_at(start), y_at(end)
    add(g,"rect",x=10,y=y0-1,width=width-20,height=max(2,y1-y0+2),fill="#e4efea")
    if y1-y0>30:
        label(g,width-22,y0+14,"窗首",11,text_anchor="end",fill="#38594c")
        label(g,width-22,y1-4,"窗末",11,text_anchor="end",fill="#38594c")
    else:
        label(g,width-22,y0+4,"练习窗口",11,text_anchor="end",fill="#38594c")
    bottom = top+len(rows)*step
    for x in (left, right):
        add(g,"line",x1=x,x2=x,y1=top,y2=bottom,stroke="#bcc8c3",stroke_width=1)
    for i, row in enumerate(rows):
        y = top+step*i
        x = left if row.hand=="左" else right
        target = left if row.to_hand=="左" else right
        if row.height==2:
            d=f"M {x} {y} L {target} {y+step}"
        else:
            bend=(x+target)/2 if x!=target else x+(26 if x==left else -26)
            d=f"M {x} {y} Q {bend} {y+step/2} {target} {y+step}"
        path=add(g,"path",d=d,stroke=color,stroke_width=3,fill="none",
                 data_from=row.time,data_to=row.due,data_ball=ball,data_height=row.height)
        if row.height==2:
            path.set("stroke-dasharray","5 4")
        label(g, action_x, y+step/2+4, f"{action(row.height)}  /  {row.height} 拍", 13)
    nodes = [(row.time,row.hand) for row in rows]+[(rows[-1].due,rows[-1].to_hand)]
    for i,(t,hand) in enumerate(nodes):
        y=top+i*step
        inside=start<=t<=end
        label(g,20,y+5,t,15,fill="#202c2d" if inside else "#65726e")
        add(g,"circle",cx=left if hand=="左" else right,cy=y,r=5.3,
            fill=color if inside else "#faf8f3",stroke=color,stroke_width=2,
            data_beat=t,data_hand=hand)
    return tostring(root, encoding="unicode")+"\n"
