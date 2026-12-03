"""Regression for returning to a pending, locally edited import."""
from pathlib import Path
import sys
from browserkit import ROOT,session,upload
dest=Path(sys.argv[1]);dest.mkdir(exist_ok=True,parents=True)
source=(ROOT/'examples/clover.picot').read_text().replace('三叶同心扣','旧版手稿')
new=source.replace('旧版手稿','手中的新稿').replace('4 -outer','5 -outer',1)
with session() as (b,url):
    p=b.new_page(viewport={'width':1366,'height':900})
    p.goto(url)
    upload(p,'三叶.picot',source)
    draft=p.locator('#library').input_value()
    p.locator('#edit').click()
    p.locator('#source').fill(new)
    p.locator('#check').click()
    p.locator('#hide-code').click()
    for sample in ['reed','tideflower','clover']:
        p.locator('#library').select_option(sample)
        p.reload()
        p.locator('#library').focus();p.keyboard.press('End')
        assert p.locator('#source').input_value()==new,'Keyboard End after library switch and reload did not recover edited custom draft'
        assert '49' in p.locator('#metrics').inner_text()
    print('Restored latest original via keyboard after three library switches + reloads; 49 DS')
    upload(p,'三叶.picot',source)
    other=p.locator('#library').input_value()
    assert other!=draft
    p.locator('#library').select_option(draft)
    assert p.locator('#source').input_value()==new
    p.screenshot(path=dest/'restored.png')
    with p.expect_download() as d:p.locator('#save').click()
    d.value.save_as(dest/'restored.picot');assert (dest/'restored.picot').read_text()==new
    upload(p,'三叶.picot',source)
    assert p.locator('#library').input_value()==other
    options=p.locator('#library option:not([hidden])').all_text_contents()
    print('Older same-name file retained separately; exact duplicate reused:',options)
    assert len(options)==5
    # Seed a V1 store on a fresh profile, then load a gallery item and recover the old custom slot.
    q=b.new_page();q.goto(url)
    q.evaluate("""v=>localStorage.setItem('picot-ledger-v1-workspace',JSON.stringify({active:'reed',drafts:{custom:v}}))""",new)
    q.reload();q.locator('#library').focus();q.keyboard.press('End')
    assert q.locator('#source').input_value()==new
    print('V1 storage migration recovered custom manuscript; file export byte-exact.',b.version)
