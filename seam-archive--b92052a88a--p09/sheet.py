"""Make a pencil-playable A4 sheet. SVG uses embedded vector marks only."""
from html import escape
from game import NAMES, WELLS

INK = "#192d2a"
MUTED = "#465d55"
HAIR = "#9eada2"
OCHRE = "#a95026"
TEAL = "#216260"

def render(survey, moves=None):
    from pencil import trace
    marks, receipts = trace(survey, moves or [])
    cells = {(m.row,m.well):m for m in marks}
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" width="210mm" height="297mm" viewBox="0 0 840 1188">',
             '<title>Seam Archive · playable survey sheet</title>',
             '<rect width="840" height="1188" fill="#faf8ed"/>']
    def rect(x,y,w,h,fill,stroke="none"):
        parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}" stroke="{stroke}"/>')
    def rule(x,y,X,Y,color=HAIR,width=1):
        parts.append(f'<path d="M{x} {y}L{X} {Y}" stroke="{color}" stroke-width="{width}"/>')
    def label(x,y,words,size=16,fill=INK,bold=False,font="sans-serif",anchor="start"):
        parts.append(f'<text x="{x}" y="{y}" fill="{fill}" font-family="{font}" font-size="{size}" font-weight="{700 if bold else 400}" text-anchor="{anchor}">{escape(str(words))}</text>')
    def contact_name(pair):
        return pair[0]+" → "+pair[1]
    label(46,59,"Seam Archive",45,bold=True,font="serif")
    label(48,90,"TWO SURVEYORS  /  FIELD SHEET" if moves is None else f"RECORDED FIELD  /  TURN {len(moves)}",15,TEAL,True)
    label(792,60,f"FIELD {survey.seed}",20,TEAL,True,anchor="end")
    label(792,90,"R  Ruststone    S  Shale    C  Chalk",15,anchor="end")
    rule(48,111,792,111,INK,2)
    label(48,147,"Public sediment strips",24,bold=True,font="serif")
    label(792,146,"Play left to right. Mark each used strip.",15,MUTED,anchor="end")
    played = sum(m.startswith(("lay ", "flip ")) for m in (moves or []))
    for i,pair in enumerate(survey.cards):
        x=48+i*94
        rect(x,164,84,58,"#e9eddf",HAIR)
        label(x+7,182,str(i+1),13,MUTED)
        if i < played:
            rule(x+59,176,x+64,181,TEAL,2)
            rule(x+64,181,x+73,171,TEAL,2)
        label(x+42,208,pair,25,bold=True,anchor="middle")
    for p in range(2):
        x=48+378*p
        color=(OCHRE,TEAL)[p]
        label(x,265,NAMES[p]+" contract",23,color,True,"serif")
        label(x,290,"    ".join(f"{contact_name(k)} +{v}" for k,v in survey.tariffs(p).items()),16)
        label(x,315,"Drills",15,MUTED)
        rect(x+51,301,15,15,"none",color)
        rect(x+76,301,15,15,"none",color)
    rule(48,337,792,337,INK,2)
    label(48,374,"Borehole section",26,bold=True,font="serif")
    label(792,374,"Read oldest to youngest  ↑",16,TEAL,True,anchor="end")
    label(48,400,"Write at the strip’s numbered row. Cross out collected letters. For contacts, skip blank and crossed-out cells.",15)
    left, top, width, step=108,451,136,29
    for col,well in enumerate(WELLS):
        x=left+col*width
        rect(x,418,width-3,27,INK)
        label(x+width/2,438,well,18,"white",True,anchor="middle")
    for r in range(9):
        y=top+r*step
        rect(left,y,width*5-3,step,("#f0f0e5" if r%2==0 else "#faf8ed"))
        rule(left,y+step,left+width*5-3,y+step)
        label(96,y+21,str(8-r) if r<8 else "Base",15,MUTED,anchor="end")
        for col,well in enumerate(WELLS):
            x=left+col*width
            rule(x,y,x,y+step)
            mark = cells.get((8-r,well))
            if mark:
                label(x+width/2,y+21,mark.rock,19,INK,True,anchor="middle")
                if mark.collected:
                    rule(x+width/2-11,y+22,x+width/2+11,y+5,MUTED,2)
                    label(x+width/2+18,y+20,mark.collected,13,TEAL)
    label(48,757,"Specimen archive",26,bold=True,font="serif")
    label(792,757,"1 per core + matching contacts",15,TEAL,True,anchor="end")
    for p in range(2):
        x=48+378*p
        label(x,789,NAMES[p]+"   /   well, layers, points",16,(OCHRE,TEAL)[p],True)
        entries = [r for r in receipts if r.player==p]
        for j in range(3):
            if j < len(entries):
                receipt = entries[j]
                layers = "".join(m.rock for m in receipt.marks)
                label(x+24,817+j*32,receipt.well+" / "+layers,17)
                label(x+340,817+j*32,f"{receipt.amount} pt" if receipt.amount==1 else f"{receipt.amount} pts",16,anchor="end")
            label(x,823+j*32,NAMES[p][0]+str(j+1),13,MUTED)
            rule(x+18,824+j*32,x+346,824+j*32)
        label(x,920,"TOTAL",14,MUTED,True)
        rule(x+63,920,x+170,920,INK)
        if moves is not None:
            label(x+75,914,sum(r.amount for r in entries),18,bold=True)
            for j in range(sum(r.regular for r in entries)):
                rule(x+52+j*25,315,x+66+j*25,302,(OCHRE,TEAL)[p],2)
    rule(48,946,792,946,INK,2)
    label(48,977,"Turn record",24,bold=True,font="serif")
    label(792,977,"L = lay   F = flip   X = core   •   Add starting well, e.g. FC",15,anchor="end")
    for j in range(14):
        x=48+(j%7)*107
        y=1002+(j//7)*36
        label(x,y+15,str(j+1),13,MUTED)
        rule(x+20,y+17,x+94,y+17)
        if moves is not None and j<len(moves):
            parts_of_move=moves[j].split()
            shorthand={"lay":"L","flip":"F","core":"X","pass":"–"}[parts_of_move[0]]
            label(x+27,y+12,shorthand+"".join(parts_of_move[1:]),17,bold=True)
    label(48,1094,"Amber starts. Each turn lay or flip the next strip across two neighbouring wells, or spend a drill",15)
    label(48,1117,"to take one whole nonempty well. On strip 8, begin closing: the other player extracts first, then",15)
    label(48,1140,"the final depositor extracts. Closing cores are free. High score wins; equal scores share the win.",15)
    parts.append("</svg>")
    return "\n".join(parts)+"\n"
