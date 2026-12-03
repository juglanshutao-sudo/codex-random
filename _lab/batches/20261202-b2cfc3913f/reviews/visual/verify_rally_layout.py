"""Check live hit rectangles, wrapping and races on the final CSS revision."""
def review(browser, page, out):
    observations={}
    for width,height in [(1360,900),(820,760),(360,740),(320,720)]:
        phone=width<600
        ctx=browser.new_context(viewport={'width':width,'height':height},has_touch=phone,is_mobile=phone)
        pg=ctx.new_page();pg.goto(page.url)
        pg.locator('#courses button').nth(2).click()
        def bx(id):
            r=pg.locator('#'+id).bounding_box()
            return [round(r['x'],2),round(r['y'],2),round(r['width'],2),round(r['height'],2)]
        h,c=bx('hint'),bx('compare')
        hg=c[0]-(h[0]+h[2]);vg=c[1]-(h[1]+h[3])
        assert max(hg,vg)>=5,(width,hg,vg,h,c)
        for k,expect in [('hint','最短余程'),('compare','原速滑行')]:
            b=pg.locator('#'+k)
            assert b.evaluate("(e)=>{const r=e.getBoundingClientRect();return e===document.elementFromPoint(r.x+r.width/2,r.y+r.height/2)}")
            (b.tap if phone else b.click)()
            assert expect in pg.locator('#message').inner_text()
        assert pg.locator('#clock').inner_text()=='00'
        assert pg.evaluate('document.documentElement.scrollWidth===innerWidth')
        if width in (1360,360,320):
            pg.evaluate('window.scrollTo(0,0)');pg.screenshot(path=out/f'aids-{width}.png')
        observations[str(width)]={'hint_xywh':h,'compare_xywh':c,'side_by_side':vg<0,'clear_space_px':round(max(hg,vg),2),'both_actions_work':True}
        ctx.close()
    return {'layout':observations}
