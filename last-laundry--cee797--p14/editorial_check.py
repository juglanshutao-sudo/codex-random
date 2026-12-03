"""对照冻结的 V1 与已出版的 PDF、HTML 复核两处审读意见。"""
import json
import re
from html.parser import HTMLParser
from pathlib import Path

import fitz

ROOT = Path(__file__).resolve().parent
PLOT = ('徒弟系上师傅的围裙', '晾衣绳被剪成两截', '母亲沿着鱼尾把布推回去', '徒弟系上围裙')

class LastVerso(HTMLParser):
    def __init__(self):
        super().__init__()
        self.last_article = self.in_verso = False
        self.text = []

    def handle_starttag(self, tag, attrs):
        if tag == 'article':
            self.last_article = dict(attrs).get('id') == 'p3'
        if tag == 'details':
            self.in_verso = self.last_article

    def handle_endtag(self, tag):
        if tag == 'details':
            self.in_verso = False
        if tag == 'article':
            self.last_article = False

    def handle_data(self, data):
        if self.in_verso:
            self.text.append(data)

def visible_readme(source):
    return re.sub(r'<details\b[^>]*>.*?</details>', '', source, flags=re.S|re.I)

def is_unspoiled(source):
    return all(item not in visible_readme(source) for item in PLOT)

def truthful_verso(source):
    return '两只口袋' not in source and '徒弟递过去的半截带着木夹。师傅把另一半塞进徒弟的衣袋。' in source

def verify_editorial():
    old=json.loads((ROOT/'evidence/v1/editorial-baseline.json').read_text())
    front=(ROOT/'README.md').read_text()
    assert not is_unspoiled(old['readme_lead'])
    assert is_unspoiled(front)
    assert not is_unspoiled(front.replace('</details>','</details>\n晾衣绳被剪成两截。'))
    assert not truthful_verso(old['verso_source'])
    assert not truthful_verso(re.sub(r'\s+','',old['verso_printed']))
    with fitz.open(ROOT/'edition/last-laundry.pdf') as pdf:
        final=re.sub(r'\s+','',pdf[7].get_text())
    parser=LastVerso()
    parser.feed((ROOT/'edition/reader.html').read_text())
    html=''.join(parser.text)
    assert truthful_verso(final) and truthful_verso(html)
    assert not truthful_verso(html+'两只口袋替了两面墙。')
    result=dict(old_readme_before_entry=old['readme_lead'],new_readme_before_entry=front.splitlines()[2],
                old_verso=old['verso_source'],new_pdf_verso=final,new_html_verso=html,
                old_lead_accepted=False,old_verso_accepted=False,
                spoiling_text_after_details_rejected=True,restored_second_pocket_rejected=True)
    (ROOT/'evidence/editorial-check.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    return result

if __name__ == '__main__':
    verify_editorial()
    print('旧稿触发两项问题；印刷本、网页和首页对照均通过。')
