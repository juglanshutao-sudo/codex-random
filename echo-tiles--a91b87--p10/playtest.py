"""Exercise the public UI using a predictable launch. Run with a local HTTP server."""
import argparse
import json
from pathlib import Path
from playwright.sync_api import sync_playwright


def capture_turn(page,actual):
    """Read observations from the player-facing chart and field log."""
    description=page.locator('#map desc').text_content()
    candidates=description.split('Possible locations: ',1)[1].split('. Exit at',1)[0]
    row=page.locator('#log li').first
    return dict(actual=actual,candidates=candidates,energy=int(page.locator('#energy').inner_text()),
                pulses=int(page.locator('#pulses').inner_text()),action=row.locator('b').inner_text(),
                observation=row.locator('span').nth(1).inner_text())

def verify_debrief(page,trace,kind,output):
    page.get_by_role('button',name='Review this run').click()
    slider=page.get_by_role('slider',name='Turn history')
    assert slider.input_value()==str(len(trace)-1)
    assert page.locator('#nextTurn').is_disabled()
    slider.focus()
    slider.press('Home')
    assert page.locator('#backTurn').is_disabled()
    replayed=[]
    for i,frame in enumerate(trace):
        prior=trace[max(0,i-1)]
        assert page.locator('#replayTurn').inner_text().lower()==f'turn {i} of {len(trace)-1}'
        assert page.locator('#actual').inner_text()==(prior['actual']+' → '+frame['actual'] if i else frame['actual'])
        assert page.locator('#before').inner_text()==(prior['candidates'] if i else '—')
        assert page.locator('#after').inner_text()==frame['candidates']
        assert int(page.locator('#remaining').inner_text())==frame['energy']
        assert int(page.locator('#charges').inner_text())==frame['pulses']
        detail=page.locator('#observation').inner_text()
        if i:
            assert frame['observation'].split('　')[-1] in detail
        points=page.locator('#replayMap polyline').get_attribute('points').split()
        assert len(points)==i+1
        def center(coordinate):
            x=ord(coordinate[0])-65
            y=int(coordinate[1:])-1
            return f'{17+x*24+12},{16+y*24+12}'
        assert points==[center(t['actual']) for t in trace[:i+1]]
        replayed.append(dict(turn=i,**frame,debrief=detail))
        if (kind=='win' and i==8) or (kind=='loss' and i==1):
            page.screenshot(path=output/f'debrief-{kind}.png')
        if i<len(trace)-1:
            page.locator('#nextTurn').click()
    assert page.locator('#nextTurn').is_disabled()
    page.locator('#backTurn').click()
    slider.focus()
    slider.press('End')
    assert slider.input_value()==str(len(trace)-1)
    page.keyboard.press('Escape')
    assert not page.locator('#debrief').is_visible()
    page.wait_for_function("document.getElementById('replayMap').childElementCount===0")
    assert page.locator('#openReplay').evaluate('e=>document.activeElement===e')
    print(f'{kind}: verified {len(trace)} debrief frames, previous/next candidate sets, observed outcomes, position, path points, turns, pulses, endpoint and keyboard controls.')
    return replayed

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--url', default='http://127.0.0.1:8310')
    parser.add_argument('--output', type=Path, default=Path('evidence'))
    args = parser.parse_args()
    args.output.mkdir(exist_ok=True, parents=True)
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
        page = browser.new_page(viewport={'width': 1360,'height': 900})
        errors=[]
        page.on('pageerror',lambda err: errors.append(str(err)))
        page.add_init_script('Math.random=()=>0')
        page.goto(args.url)
        page.get_by_text('6 possible locations',exact=True).wait_for()
        assert not page.locator('#openReplay').is_visible()
        page.wait_for_function("document.getElementById('replayMap').childElementCount===0")
        assert 'Recorded position' not in page.locator('#map desc').text_content()
        win=[capture_turn(page,'B2')]
        page.screenshot(path=args.output/'desktop.png')
        page.get_by_role('button', name='Field guide').click()
        page.keyboard.press('ArrowRight')
        assert page.locator('#energy').inner_text()=='17'
        page.get_by_role('button',name='Return to chart').click()
        page.locator('#audio').click()
        assert page.locator('#audio').inner_text()=='Sound on'
        page.keyboard.press('p')
        assert page.locator('#feedback').inner_text()=='Pulse returned. Position fixed at B2.'
        page.reload()
        assert page.locator('#energy').inner_text()=='16'
        assert page.locator('#audio').inner_text()=='Sound on'
        page.locator('#restart').click()
        page.locator('#cancel').click()
        assert page.locator('#pulses').inner_text()=='02'
        print('Desktop: guide isolates keys, pulse 0/3/2/0 fixes B2; reload/decline reset preserved turn 1.')
        win.append(capture_turn(page,'B2'))
        route=['C2','D2','E2','E3','E4','E5','F5','F6','F7','G7','H7','I7','J7']
        for action,position in zip('EEESSSESSEEEE',route,strict=True):
            page.locator(f'button[data-dir="{action}"]').click()
            win.append(capture_turn(page,position))
        assert 'Exit reached at J7 in 14 turns.' in page.locator('#feedback').inner_text()
        assert page.locator('#costs').inner_text()=='13 walked · 1 pulse · 0 wall contacts'
        assert page.locator('#pulse').is_disabled()
        page.screenshot(path=args.output/'win.png')
        traces={'win':verify_debrief(page,win,'win',args.output)}
        page.locator('#advance').click()
        assert not page.locator('#openReplay').is_visible()
        loss=[capture_turn(page,'B2')]
        page.keyboard.press('p')
        loss.append(capture_turn(page,'B2'))
        assert page.locator('#count').inner_text().lower()=='2 possible locations'
        twin=browser.new_page()
        twin.add_init_script('Math.random=()=>0.18')
        twin.goto(args.url)
        twin.locator('.chapter').nth(1).click()
        twin.keyboard.press('p')
        for selector in ['#map','#feedback','#textmap','#log','#readings','#replayMap','#actual']:
            assert twin.locator(selector).inner_html()==page.locator(selector).inner_html()
        assert not twin.locator('#openReplay').is_visible()
        twin.close()
        print('Fairness: the observationally identical B2/H2 starts expose identical chart, text alternative, feedback, readings and log after the first pulse.')
        page.set_viewport_size({'width':390,'height':844})
        page.screenshot(path=args.output/'mobile.png')
        assert not page.evaluate('document.documentElement.scrollWidth>window.innerWidth')
        print('Win: J7 in 14 turns. Next chamber pulse narrows eight sites to two. Mobile width 390, no overflow.')
        for _ in range(20):
            page.keyboard.press('ArrowUp')
            loss.append(capture_turn(page,'B2'))
        assert page.locator('#feedback').inner_text()=='Out of turns. Your position was B2.'
        assert page.locator('#costs').inner_text()=='0 walked · 1 pulse · 20 wall contacts'
        page.locator('#openReplay').scroll_into_view_if_needed()
        page.screenshot(path=args.output/'loss.png')
        traces['loss']=verify_debrief(page,loss,'loss',args.output)
        (args.output/'debrief-traces.json').write_text(json.dumps(traces,indent=2)+'\n')
        page.locator('#advance').click()
        assert page.locator('#energy').inner_text()=='21'
        page.keyboard.press('p')
        page.locator('#restart').click()
        page.locator('#replace').click()
        assert page.locator('#log li').count()==1
        page.locator('.chapter').first.click()
        assert 'Exit reached' in page.locator('#feedback').inner_text()
        page.reload()
        page.locator('#openReplay').click()
        assert page.locator('#replaySeek').input_value()=='14'
        assert page.locator('#actual').inner_text()=='I7 → J7'
        page.locator('#closeReplay').click()
        page.locator('.chapter').last.click()
        for _ in range(2):
            page.keyboard.press('p')
        assert page.locator('#pulse').is_disabled()
        page.keyboard.press('p')
        assert page.locator('#energy').inner_text()=='21'
        page.reload()
        assert page.locator('#pulses').inner_text()=='00'
        assert not errors,errors
        print('Loss: 0 turns at B2; replay and confirmed reset restored budgets. Chapter return restored win. Exhausted pulse is inert. No browser errors.')
        print('Chromium',browser.version)
        browser.close()
if __name__=='__main__':
    main()
