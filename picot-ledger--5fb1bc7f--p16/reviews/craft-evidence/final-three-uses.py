"""Run with the frozen project's root directory as the working directory."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path.cwd()/'tests'))
from browserkit import session,upload
fixture='''title 三次共耳
R First 0 0 -65 -55 20 : 3 -tag 2
RW
R Second 0 0 0 -85 25 : 2 +First.tag 1 +First.tag 3
RW
R Last 0 0 65 -55 20 : 2 +First.tag 2
'''
with session() as (b,url):
    pg=b.new_page(viewport={'width':390,'height':844})
    pg.goto(url);upload(pg,'three.picot',fixture)
    pg.locator('#detail [data-ear="First.tag"]').click()
    ids=pg.locator('#trace [data-branch]').evaluate_all('nodes=>nodes.map(n=>n.dataset.branch)')
    print('distinct uses',ids)
    assert len(set(ids))==3
    for eid,step,face in zip(ids,['3','3','5'],['反面施工','反面施工','正面施工']):
        pg.locator('#trace [data-branch="'+eid+'"]').click()
        assert pg.locator('#step').input_value()==step and face in pg.locator('#detail').inner_text()
        assert pg.locator('#detail .focused-token').inner_text()=='+First.tag'
        marks=pg.locator('#chart [data-origin-marker]').evaluate_all('nodes=>nodes.map(n=>n.dataset.originMarker)')
        assert marks==['3']
        pg.locator('#trace [data-to="origin"]').click()
        assert pg.locator('#step').input_value()=='1' and pg.locator('#detail .focused-token').inner_text()=='-tag'
        pg.locator('#detail [data-return="'+eid+'"]').click()
        assert pg.locator('#step').input_value()==step
        print('use E'+eid,'step',step,face,'-> same origin E3 on front step #1 -> exact original use')
        pg.locator('#trace [data-to="origin"]').click()
