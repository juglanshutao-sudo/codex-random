"""Inspect interactive actions, their visible labels and the linear HTML edition."""
from html.parser import HTMLParser
import hashlib
import json
from pathlib import Path
import pymupdf as pdf

ROOT=Path(__file__).resolve().parents[1]
BOOK=ROOT/"book"

class Contents(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids=[];self.links=[];self.text=[];self.marks=[]
    def handle_starttag(self,tag,attrs):
        at=dict(attrs)
        if "id" in at:self.ids.append(at["id"])
        if tag=="a":self.links.append(at["href"])
        if tag in ("h1","h2","h3","summary","main"):self.marks.append(tag)
    def handle_data(self,raw):
        self.text.append(raw)

def run():
    story=json.loads((BOOK/"story.json").read_text())
    graph=[]
    with pdf.open(BOOK/"reader.pdf") as doc:
        for n,p in enumerate(doc):
            edges=[]
            for l in p.get_links():
                assert l["kind"]==pdf.LINK_GOTO
                r=l["from"]
                visible=p.get_textbox(r).strip()
                assert visible and r.height>=28,(n,visible,r)
                assert 0<=l["page"]<13
                edges.append((visible,l["page"]+1))
            graph.append(edges)
        for start,other in ((0,6),(6,0)):
            for k in range(6):
                edges=dict(graph[start+k]);targets=set(edges.values())
                assert other+1 in targets
                if k<5:assert start+k+2 in targets
                else:assert 13 in targets
                if 0<k<5:
                    s=story["voices"][start//6]["pages"][k-1]
                    matched=[j for j,q in enumerate(story["voices"][other//6]["pages"],1) if q["obj"]==s["obj"]]
                    assert edges["对读"+("清晨" if other else "夜班")+"物证 "+s["obj"]]==other+matched[0]+1
        assert {t for _,t in graph[12]}=={1,6,7,12}
        for p in doc:
            # Ensure every Chinese headline also has raster ink (a searchable
            # character mapping alone once masked missing CID outlines).
            region=pdf.Rect(31,106,230,136) if p.number not in (0,6,12) else pdf.Rect(32,103,289,151)
            if p.number==12:region=pdf.Rect(32,76,244,109)
            pix=p.get_pixmap(matrix=pdf.Matrix(1,1),clip=region,colorspace=pdf.csGRAY)
            assert sum(i<155 for i in pix.samples)>120,(p.number,region)
    with pdf.open(BOOK/"three-sheets.pdf") as press:assert all(not p.get_links() for p in press)
    html=Contents();html.feed((BOOK/"accessible.html").read_text())
    assert len(html.ids)==len(set(html.ids)) and all(link[1:] in html.ids for link in html.links)
    content="".join(html.text)
    for side in story["voices"]:
        for item in side["pages"]:
            assert item["body"] in content and item["alt"] in content and item["caption"] in content
    assert html.marks.count("summary")==12 and html.marks.count("main")==1
    print(json.dumps({"pdf_actions":sum(map(len,graph)),"actions_by_page":graph,"html_anchor_links":len(html.links),
                      "unique_anchor_targets":len(html.ids),"description_disclosures":12,"chinese_heading_raster_ink_verified":13,
                      "sha256":{name:hashlib.sha256((BOOK/name).read_bytes()).hexdigest() for name in ("reader.pdf","accessible.html","full-text.txt")}},
                     ensure_ascii=False,indent=2))

if __name__=="__main__":
    run()
