from common import HERE,ROOT,view
project=next(ROOT.glob('induction-*'))

def user(page,tag):
    click=page.click
    def seed(n):
        if page.locator('#dialog').is_visible(): click('#close')
        click('#new');page.fill('#seed',str(n));page.locator('#deal button').last.click()
    def claim(rule):
        page.select_option('#rule',label=rule);click('#claim')
    def text(el):return page.locator(el).inner_text()
    seed(730412)
    claim('同纹相引')
    first=text('#known-conflict')
    print('Initial contradicted claim:',first)
    assert '开局' in first and '辰星 1 → 日轮 1' in first
    click('#back')
    assert text('#seals')=='2'
    claim('同纹相引');click('#confirm');click('#revise')
    claim('同纹相引')
    second=text('#known-conflict');print('Repeat:',second)
    assert '裁判反例' in second and '日轮 1 → 辰星 1' in second
    click('#confirm');assert '裁定印已用尽' in text('#modal')
    seed(730412)
    click('#plan')
    page.select_option('#hyp-a',label='同数相引');page.select_option('#hyp-b',label='异纹相引')
    page.select_option('#probe','0')
    print('Prediction:',text('#forecast'))
    assert '甲预测通过，乙预测拒绝' in text('#forecast')
    expect=page.locator('.splitgroups p').all_text_contents()
    assert expect[0]=='同数相引' and '星纹顺行' in expect[1]
    page.screenshot(path=HERE/f'P12-{tag}.png')
    page.keyboard.press('Escape')
    assert text('#trials')=='6' and text('#seals')=='2'
    click('#plan');page.select_option('#hyp-a',label='同数相引');page.select_option('#hyp-b',label='异纹相引')
    page.select_option('#probe','0');click('#run-probe')
    assert '通过' in text('#message') and text('#trials')=='5'
    click('#journal');page.get_by_text('试出前的预测分组',exact=True).click()
    assert '当时比较了 同数相引、异纹相引' in text('#modal')
    assert page.locator('.splitgroups p').all_text_contents()==expect
    click('#prev');assert '试出前的预测分组' not in text('#modal')
    click('#close');page.reload()
    claim('同数相引');assert not page.locator('#known-conflict').count()
    click('#confirm');assert '规则已破译' in text('#modal')
    print('Comparing and cancelling was free; paid experiment, archived predictions, reload and unique-hypothesis victory verified.')
view(project,user)
print('PASS')
