"""Compare downloaded object ownership and paper finishing on frozen art."""
import json
import numpy as np
from PIL import Image, ImageDraw

def review(browser,context,p,project,temp,out):
    def upload(rec):
        p.locator('#file').set_input_files({'name':'test.json','mimeType':'application/json','buffer':json.dumps(rec).encode()})
        p.wait_for_function("document.querySelector('#status').textContent.includes('已读入')")
    def grab(kind):
        with p.expect_download() as e:p.locator('#'+kind).click()
        f=temp/f'final-{kind}.png';e.value.save_as(f)
        return np.asarray(Image.open(f).convert('RGBA')).copy()
    start=json.loads((out.parent/'P11-V1/ship-crossing.json').read_text())
    numbers={}
    for scene,xref in [('departure',.555),('missed',.23),('home',.748)]:
        mask=np.asarray(Image.open(project/'plates'/f'{scene}-subject.png').convert('L'))==255
        ys,xs=np.where(mask)
        cases=[('west',[[.96,0],[.96,1]]),('east',[[.045,0],[.045,1]]),('both',[[xref,0],[xref,1]])]
        if scene=='departure':
            cases.extend([('review-crossing',start['anchors']),('outside-silhouette',[[.33,0],[.33,285/599],[.435,325/599],[.33,350/599],[.33,1]])])
        for kind,anchors in cases:
            upload({**start,'anchors':anchors,'scene':scene})
            claim=p.locator('#status').inner_text()
            w,e=grab('west'),grab('east')
            counts=[int(np.count_nonzero(h[:,:,3][mask])) for h in (w,e)]
            assert sum(counts)==int(mask.sum())
            expected='留在左岸' if counts[1]==0 else '随右岸' if counts[0]==0 else '分给了两岸'
            assert expected in claim
            intent={'west':'留在左岸','east':'随右岸','both':'分给了两岸','review-crossing':'分给了两岸','outside-silhouette':'随右岸'}[kind]
            assert intent==expected
            boxed=int(np.count_nonzero(w[ys.min():ys.max()+1,xs.min():xs.max()+1,3]))
            if kind=='outside-silhouette':assert boxed>0
            numbers[f'{scene}/{kind}']={'west_east':counts,'claimed':expected,'west_in_object_bbox':boxed}
    # Download both finishing treatments for one identical crack, isolate the
    # mounted art from the footer and count where the two PNGs differ.
    upload({**start,'finish':'fiber/3','scene':'home','seed':77491})
    fiber=grab('poster');left=grab('west');right=grab('east')
    p.locator('#finish').select_option('pulp/1')
    legacy=grab('poster')
    assert np.array_equal(left,grab('west')) and np.array_equal(right,grab('east'))
    changed=np.any(fiber[32:632,:]!=legacy[32:632,:],axis=2)
    seam=(left[:,:,3]>0).sum(axis=1);gap=start['gap'];left_edge=76+seam-gap//2;right_edge=76+seam+(gap-gap//2)
    x=np.arange(1152)[None,:]
    outside=(x<left_edge[:,None]-32)|(x>right_edge[:,None]+32)
    assert changed.sum()>1500
    rows,cols=np.where(changed)
    # A steep diagonal stroke can extend by a few rows; exclude the sharp turn.
    ordinary=~((rows>=363)&(rows<=410))
    assert not np.any(outside[rows[ordinary],cols[ordinary]])
    p.locator('#finish').select_option('fiber/3');assert np.array_equal(fiber,grab('poster'))
    p.locator('#seed').fill('4747');p.locator('#apply').click()
    second=grab('poster');assert not np.array_equal(second,fiber)
    p.locator('#gap').fill('0')
    source=np.asarray(Image.open(project/'plates/home.png').convert('RGBA'))
    assert np.array_equal(grab('poster')[32:632,76:1076],source)
    assert p.locator('#gap').input_value()=='0'
    p.locator('#gap').fill(str(gap))
    mobile=browser.new_context(viewport={'width':360,'height':740},has_touch=True,is_mobile=True,reduced_motion='reduce')
    m=mobile.new_page();m.goto(p.url);m.locator('[data-scene=home]').tap();m.locator('#bend').tap()
    m.evaluate('window.scrollTo(0,0)');m.screenshot(path=out/'mobile-fibers.png');mobile.close()
    crops=Image.new("RGB",(720,458),"white");d=ImageDraw.Draw(crops)
    for i,(name,img) in enumerate([("pulp/1",legacy),("fiber/3",fiber)]):
        patch=Image.fromarray(img[385:495,505:685]).resize((360,220),Image.Resampling.NEAREST)
        crops.paste(patch,(i*360,20));d.text((i*360+4,4),name,fill="black")
        patch=Image.fromarray(img[430:530,612:762]).resize((300,200),Image.Resampling.NEAREST)
        crops.paste(patch,(i*360,250))
    crops.save(out/'paper-rims.png')
    return {'ownership_cases':numbers,'finish_different_pixels_in_art':int(changed.sum()),'identical_parts_across_finishes':True,'closed_paper_equals_original_pixels':int(source.shape[0]*source.shape[1]),'same_finish_reprinted_exactly':True}
