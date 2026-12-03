import json
from common import HERE,ROOT,view
project=next(ROOT.glob('crossing-*'))

def play(page,tag):
    def click(id_):page.click('#'+id_)
    def action(c):page.locator(f'[data-c="{c}"]').click()
    def text(css):return page.locator(css).inner_text()
    def start(seed):
        click('resetBtn');page.fill('#seedIn',seed);click('seedGo')
    records=[]
    for c in ['pick:0','pick:2']:
        start('024');action(c);click('reviewBtn')
        records.append(text('.pairRecord'));click('closeDialog')
    print('Independent pair choices',records)
    assert '1 + 3 = 4' in records[0] and '1 + 5 = 6' in records[1] and records[0]!=records[1]
    click('practice');click('startPractice')
    preview=text('.preview')
    print('At gate',preview)
    def walk(anchor):
        action('anchor:'+str(anchor))
        for c in ['roll','pick:0','roll','pick:1','roll','pick:1','roll']:action(c)
        return text('#play .playBody')
    left=walk(0);print('First branch',left)
    assert '跌过 3 号交点' in left and '脊线 2 → 0' in left
    click('reviewBtn')
    while not page.locator('#fork').count():click('prev')
    click('fork')
    second=walk(1);print('Fork branch',second)
    assert '3 格锚截停' in second and '明日从脊线 2、溪线 3 出发' in second
    page.screenshot(path=HERE/f'P13-{tag}.png')
    page.reload();assert text('#play .playBody')==second
    click('reviewBtn');page.select_option('#sourceSel','previous')
    assert '跌过 3 号交点' in text('#dialogBody') and '脊线 2 → 0' in text('#dialogBody')
    click('closeDialog')
    # Verify capped labels on the old winning route and exact terminal state.
    start('024');fx=json.loads((project/'examples/win.json').read_text());seen=False
    for i,c in enumerate(fx['commands']):
        if '8 / 9' in text('#progress'):
            for button in page.locator('button.option:enabled').all():
                visible=button.inner_text();name=button.get_attribute('aria-label')
                if '脊线 +1' in visible and '1+3' in visible:
                    print('Summit cap',i,visible.replace('\n',' '),name)
                    assert '前进1格' in name;seen=True
        action(c)
    assert seen and '胜利' in text('#play')
    start('mountain-review')
    for _ in range(38):
        if page.locator('#sameAgain').count():break
        choices=page.locator('[data-c^="pick:"]:enabled')
        if choices.count():choices.first.click()
        elif page.locator('[data-c^="anchor:"]').count():action('anchor:1')
        elif page.locator('[data-c="bank"]').count():action('bank')
        else:action('next')
    assert '未能会师' in text('#play')
    click('reviewBtn')
    assert '未能会师' in text('.runOutcome')
    page.select_option('#sourceSel','previous');assert '胜利' in text('.runOutcome')
    print('Archived different-seed win vs subsequent loss:',text('.steps'),text('.runOutcome'))
    click('closeDialog')
view(project,play)
print('PASS')
