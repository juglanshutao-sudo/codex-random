"""Lay out the four-seat model's fixed base and detachable ring at 1:1."""
import json
import sys
from pathlib import Path
import cairo

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from press import circ,line,txt,rect,INK,MOSS,RED,GREY,SERIF,MONO,xy


def build(path):
    data=json.loads((ROOT/'v0/four-seats.json').read_text())['setup']
    surf=cairo.PDFSurface(str(path),210*72/25.4,297*72/25.4)
    surf.set_metadata(cairo.PDF_METADATA_CREATE_DATE,'2026-12-02T00:00:00Z')
    c=cairo.Context(surf); c.scale(72/25.4/4,72/25.4/4)
    txt(c,42,39,'转到你跟前　／　四席实验',38,INK,SERIF,True)
    txt(c,45,112,'底盘与内盘各一。剪下右圆，对准左圆心，上北右东。',21,GREY)
    for cx in (217,615):
        circ(c,cx,408,142,None,INK,2); circ(c,cx,408,5,None,MOSS)
    for i,char in enumerate('北东南西'):
        x,y=xy(217,408,183,i*90)
        txt(c,x,y-12,char+'愿'+data['wishes'][i],18,MOSS,bold=True,align='center')
        x,y=xy(615,408,88,i*90)
        txt(c,x,y-18,data['platter'][i]+'×3',24,INK,SERIF,True,'center')
        a,b=xy(615,408,142,i*90+45)
        line(c,615,408,a,b,GREY)
    txt(c,217,615,'固定桌底',22,MOSS,bold=True,align='center')
    txt(c,615,615,'活动菜盘',22,MOSS,bold=True,align='center')
    line(c,42,691,798,691,MOSS)
    for i,strg in enumerate([
        '备十二枚豆子，按图每格放三份。六回都不上新菜。',
        '每回选逆一格、原地或顺一格。只准亮席各夹一份，空盘就记空。',
        '六回：北南　东西　北东　南西　北西　东南。',
        '六回以后，每席实际吃够两份且吃到心愿，即为赢局。',
        '试走这局：0，−1，0，+1，+1，+1（顺为正）。',
        '第二回看一眼：谁在第一回错过了心愿，还能在哪回赶上？']):
        txt(c,46,727+i*48,strg,19,INK)
    txt(c,45,1068,'V0　／　四席、六回、每盘三份、四种偏好',16,RED)
    c.show_page(); surf.finish()


if __name__=='__main__':
    build(Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/'v0/four-seat-template.pdf')
