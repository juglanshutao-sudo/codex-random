"""Build the static, local-first exhibition using this batch's project records."""
import json
from pathlib import Path
from urllib.parse import quote

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
BATCH = HERE.name
CATEGORIES = {'A':'视觉艺术', 'B':'游戏', 'C':'实用软件', 'D':'创作工具',
              'E':'AI 工作流', 'F':'工程与科研', 'G':'基础系统'}
THUMBS = {
    'P01':'evidence/boundaries/boundary.png', 'P02':'results/heldout/heldout.png',
    'P03':'evidence/order-controls.png', 'P04':'results/v4/figure.png',
    'P05':'review-demo/overlay.png', 'P06':'demo/v3-selected/review.png',
    'P07':'evidence/print-proof.png', 'P08':'evidence/v3/back-witness.png',
    'P09':'evidence/v3/print-contact.jpg', 'P10':'evidence/v3/final/branch-victory.png', 'P11':'evidence/v3/comparison.png',
    'P12':'evidence/v3-desktop.png', 'P13':'examples/corner-difference.png', 'P14':'examples/width-transition.png',
}

EDITIONS = {
    'P07':('双卡印样','demo/双卡印样.pdf'),
    'P08':('施工工单','evidence/v3/three-faults/workorder.pdf'),
    'P09':('双面印本','evidence/v3/personal-a4.pdf'),
    'P10':('双面题卡','demo/cards-a4.pdf'),
    'P12':('修订校样','examples/after/index.html'),
}

def link(directory, relative):
    if not isinstance(relative,str) or not relative or not (directory/relative).exists(): return None
    return '../../../'+quote(directory.name)+'/'+quote(relative)

def render():
    source=json.loads((HERE/'discovery.json').read_text())
    items=[]
    for brief in (x for x in source if not x['backup']):
        project=ROOT/brief['project_path']
        meta=project/'project.json'
        d=json.loads(meta.read_text()) if meta.exists() else {}
        thumb=THUMBS.get(brief['slot'])
        edition_label,edition=EDITIONS.get(brief['slot'],(None,None))
        run=d.get('run')
        if isinstance(run,list): run=' / '.join(run)
        items.append(dict(slot=brief['slot'], title=d.get('title',brief['title']), category=brief['category'],
            categoryName=CATEGORIES[brief['category']], mechanism=d.get('summary') or d.get('core_mechanism') or brief['mechanism'],
            status=d.get('status','已登记'),version=d.get('version',''), thumbnail=link(project,thumb),
            demo=link(project,'index.html') or link(project,d.get('demo')),edition=link(project,edition),edition_label=edition_label,review=link(project,d.get('review')),run=run,
            readme=link(project,'README.md'),source='https://github.com/juglanshutao-sudo/codex-random/tree/batch/20261202-c42c47b00d5e/'+quote(project.name)))
    template=(HERE/'showcase-template.html').read_text()
    return template.replace('<!--DATA-->',json.dumps(items,ensure_ascii=False).replace('<','\\u003c'))

if __name__=='__main__':
    (HERE/'index.html').write_text(render())
