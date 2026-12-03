"""Exercise two co-located source references independently through the actual UI."""
import sys
from pathlib import Path
from browserkit import session,upload
dest=Path(sys.argv[1]);dest.mkdir(exist_ok=True,parents=True)
fixture=(Path(__file__).parent/'fixtures'/'cross-face.picot').read_text()
with session() as (b,url):
    p=b.new_page(viewport={'width':1366,'height':960})
    p.goto(url)
    p.locator('#step').select_option('21')
    print('Closure step #21 individually selectable join actions:',p.locator('#detail [data-track]').count(),flush=True)
    if '--baseline' in sys.argv:
        assert p.locator('#detail [data-track]').count()==0
        sys.exit(0)
    def select_join(event):
        p.locator(f'#detail [data-track="{event}"]').click()
    def marked(j,source):
        assert p.locator(f'#chart [data-use-marker="{j}"]').count()==1
        assert p.locator(f'#chart [data-origin-marker="{source}"]').count()==1
    for j,source,target_step in [(103,91,'17'),(111,3,'1')]:
        select_join(j);marked(j,source)
        p.locator('#trace [data-to="origin"]').click()
        assert p.locator('#step').input_value()==target_step
        assert p.locator(f'#detail .focused-token').inner_text().startswith('-')
        p.locator('#trace [data-to="use"]').click()
        assert p.locator('#step').input_value()=='21'
        assert p.locator('#detail .focused-token').inner_text().startswith('+')
    upload(p,'shared.picot',fixture)
    p.locator('#step').select_option('3')
    p.locator('#step').select_option('1')
    p.locator('#detail [data-ear="A.hub"]').click()
    assert p.locator('#trace [data-branch]').count()==2
    p.locator('#trace [data-branch="9"]').click()
    for j in [9,11]:
        select_join(j);marked(j,3)
        assert '反面' in p.locator('#trace').inner_text()
        p.locator('#trace [data-to="origin"]').click()
        assert '正面施工' in p.locator('#detail').inner_text()
        branches=p.locator('#trace [data-branch]')
        assert branches.count()==2
        branches.nth(0 if j==9 else 1).click()
        assert p.locator('#step').input_value()=='3'
        marked(j,3)
    p.screenshot(path=dest/'two-joins.png',full_page=True)
    p.locator('#trace [data-to="origin"]').click()
    p.screenshot(path=dest/'source-branches.png',full_page=True)
    # Select the first path from the drawing and reach the second reference from its picot.
    p.locator('#chart [data-join="9"] [data-hit]').click(force=True)
    assert p.locator('#step').input_value()=='3'
    marked(9,3)
    p.locator('#chart [data-origin-marker="3"]').click()
    assert p.locator('#step').input_value()=='1'
    p.locator('#trace [data-branch="11"]').click();marked(11,3)
    p.locator('#edit').click()
    bad=fixture.replace('3 -hub 2','3 +B.tip 2').replace('2 +A.hub 1','2 -tip 1')
    p.locator('#source').fill(bad);p.locator('#check').click();p.locator('#hide-code').click()
    assert p.locator('#svg').is_disabled()
    p.locator('#step').select_option('1');select_join(3)
    assert '尚未形成' in p.locator('#trace').inner_text()
    assert p.locator('#trace [data-to="origin"]').count()==0
    p.screenshot(path=dest/'future-trace.png',full_page=True)
    p.locator('#step').select_option('3');select_join(11)
    assert '全谱无' in p.locator('#trace').inner_text()
    assert p.locator('#chart [data-origin-marker]').count()==0
    # Narrow screen: card-to-diagram and diagram-to-ledger.
    p.set_viewport_size({'width':390,'height':844})
    upload(p,'shared.picot',fixture)
    p.locator('#step').select_option('3');select_join(11);marked(11,3)
    p.screenshot(path=dest/'mobile-trace.png',full_page=True)
    p.locator('#trace [data-to="origin"]').click()
    assert p.locator('#detail .focused-token').inner_text()=='-hub'
    p.locator('#detail [data-return="11"]').click()
    assert p.locator('#detail .focused-token').inner_text()=='+A.hub'
    assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
    print('Two closure branches E103/E111 reached E91/E3 and returned to #21; two uses E9/E11 reached the same E3, then independently returned to token 2/4.')
    print('Diagram click, source reverse lookup, cross-face trace, future/missing diagnostics and narrow-screen round trips passed.',b.version)
