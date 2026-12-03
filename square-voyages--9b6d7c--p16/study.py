"""Rebuild six exact certificates and their portable offline reading exhibit."""
import argparse
import json
from pathlib import Path
from src.voyages import solve

ROOT=Path(__file__).resolve().parent
POINTS = [('1/2','1/3'), ('1/2','1/2'), ('1/3','1/2')]


def flights():
    return [[solve(dict(h=[1,3,2],v=[2,3,1],sheet=2,x=x,y=y,dx=speed,dy=speed))
             for x,y in POINTS] for speed in (1,2)]


def exhibit(data):
    def source(name):
        return (ROOT/name).read_text(encoding='utf-8')
    page=source('static/index.html')
    style=source('static/style.css')+source('src/study.css')
    page=page.replace('<link rel="stylesheet" href="style.css">', '<style>'+style+'</style>')
    page=page.replace('<html lang="zh-CN">','<html lang="zh-CN" class="study-mode">')
    page=page.replace('<title>方格航线 · 平移曲面实验</title>','<title>先穿哪条边？ · 方格航线</title>')
    page=page.replace('<h1>方格航线</h1>','<h1>先穿哪条边？</h1>')
    page=page.replace('一条直线穿过粘合边，何时能回到同一张方格的原位？',
                      '左右互换起点坐标，再将速度加倍。比较边词、回合数与首返时间。')
    page=page.replace('<div class="layout">',source('src/study-panel.html')+'<div class="layout">')
    page=page.replace('<span>选择一行可回看该段</span>',
                      '<button class="study-save" id="study-save">下载本例证书</button>')
    script='<script id="study-data" type="application/json">'+json.dumps(data,separators=(',',':'))+'</script>'
    for file in ('static/app.js','src/study.js'):
        script += '<script>'+source(file)+'</script>'
    return page.replace('<script src="app.js"></script>',script)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--html',action='store_true')
    args=p.parse_args()
    print(exhibit(flights()) if args.html else json.dumps(flights(),indent=2))
