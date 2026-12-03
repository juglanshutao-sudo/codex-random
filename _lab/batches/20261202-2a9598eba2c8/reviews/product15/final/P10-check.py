import json,sys
from playwright.sync_api import expect
from common import HERE, ROOT, run, view, tempfile, Path

project=next(ROOT.glob('cue-*'))
def cue(*args,code=0):return run([sys.executable,'-B','cue.py',*args],project,code)
with tempfile.TemporaryDirectory() as temp:
    t=Path(temp)
    input=HERE.parent/'p10-external.ttml'
    # New tied branch: both rows reach 3.5s and should jointly determine the prior parallel end.
    xml=input.read_text().replace('begin="25t" dur="50t"','begin="25t" dur="125t"')
    (t/'tied.ttml').write_text(xml)
    cue('export',t/'tied.ttml',t/'report')
    trace=json.loads((t/'report/trace.json').read_text())
    assert [(r['start_s'],r['end_s'],r['status']) for r in trace['cues']]==[('9/4','7/2','exported'),('5/2','7/2','exported'),('29/8','5','exported'),('21/4','5','outside')]
    cli=cue('inspect',t/'report','C0003')
    out=run(['ffprobe','-v','error','-show_entries','packet=pts_time,duration_time','-of','csv=p=0',str(t/'report/subtitles.vtt')],project)
    assert '3.625000,1.375000' in out
    cue('export',HERE.parent/'p10-hidden.ttml',t/'hidden',code=2)
    assert not (t/'hidden').exists()
    style='<head><styling><style xml:id="hide" tts:visibility="hidden"/></styling></head>'
    headed=(HERE.parent/'p10-hidden.ttml').read_text().replace('<body>',style+'<body>').replace('tts:display="none"','style="hide"')
    (t/'headed.ttml').write_text(headed)
    out=cue('export',t/'headed.ttml',t/'hidden-head',code=2)
    assert 'head' in out and not (t/'hidden-head').exists()
    def operate(page,tag):
        page.locator('#cue-list a[href="#C0003"]').focus()
        page.keyboard.press('Enter')
        active=page.locator('.panel.active')
        assert '29/8 s' in active.inner_text() and '00:00:03.625' in active.inner_text()
        active.get_by_role('link',name='顺序前驱',exact=False).click()
        links=active.get_by_role('link',name='决定组终点的子项',exact=False)
        labels=links.all_text_contents()
        print('Tied causal branches',labels)
        assert len(labels)==2 and all(any(token in label for label in labels) for token in ('左声道','右声道'))
        page.screenshot(path=HERE/f'P10-{tag}.png')
        for child in ('左声道','右声道'):
            links.filter(has_text=child).click()
            expect(active.locator('h2')).to_have_text(child)
            page.go_back()
        page.go_back()
        expect(active.locator('h2')).to_have_text('Cue & response')
        active.get_by_role('link',name='祖先上界',exact=False).click()
        page.wait_for_function("document.querySelector('.panel.active').id===location.hash.slice(1)")
        assert 'dur=3s' in active.inner_text()
        print('Limiter',active.locator('h2').inner_text(),active.locator('.list-back').evaluate('el => [el.getBoundingClientRect().toJSON(),getComputedStyle(el).display,getComputedStyle(el.parentElement).display]'),flush=True)
        active.get_by_role('link',name='返回字幕目录').click()
        with page.expect_download() as dl:page.get_by_role('link',name='下载 WebVTT').click()
        assert dl.value.path().read_bytes()==(t/'report/subtitles.vtt').read_bytes()
        print('Both branches, previous cue, limiting parent and byte-identical download verified.')
    view(t/'report',operate)
print('PASS')
