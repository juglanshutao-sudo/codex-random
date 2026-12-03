from playwright.sync_api import expect
def ready(p):p.locator('#openSave:enabled').wait_for()
def draft(p,name,total,target,method,edges,motifs):
 for k,v in [('name',name),('old',total),('target',target),('edges',edges),('motifs',motifs)]:p.locator('#'+k).fill(str(v))
 p.locator('label:has([value="'+method+'"])').click();p.locator('form button').click();p.locator('#save').click();ready(p)
def ck(p,i):p.locator('#steps input').nth(i-1).check();ready(p)
def checked(p):return p.locator('#steps input').evaluate_all("(a)=>a.flatMap((b,i)=>b.checked?[i+1]:[])")
def openname(p,name):
 p.locator('#openSave').click();p.locator('#libraryList button').filter(has=p.get_by_text(name,exact=True)).click();ready(p)
ready(pg);draft(pg,'Waist',24,21,'k2tog',1,'6–9,15–18');ck(pg,1)
b=ctx.new_page();b.goto(url);ready(b);draft(pg,'New sleeve',60,69,'M1',0,'')
ck(b,2)
for page in [pg,b]:page.reload();ready(page)
assert txt(pg,'#sheetName')=='New sleeve' and checked(pg)==[] and txt(b,'#sheetName')=='Waist' and checked(b)==[1,2]
save(b,'#export','recovered-waist.json');b.pdf(path=out/'recovered-waist.pdf',format='A4')
waist=json.loads((out/'recovered-waist.json').read_text())
assert waist['completedSteps']==[1,2] and waist['anchors']==[4,12,20]
c=ctx.new_page();c.goto(url);ready(c);assert txt(c,'#sheetName')=='New sleeve'
ck(pg,4);ck(c,7);expect(c.locator('#conflict')).to_be_visible();c.locator('#keepCopy').click();ready(c)
assert checked(c)==[7];copytitle=txt(c,'#sheetName')
pg.reload();ready(pg);assert checked(pg)==[4]
c.set_viewport_size({'width':390,'height':844});openname(c,'Waist');assert checked(c)==[1,2];c.screenshot(path=out/'restored-mobile.png')
openname(c,copytitle);assert checked(c)==[7];save(c,'#export','recovered-sleeve-copy.json')
sleeve=json.loads((out/'recovered-sleeve-copy.json').read_text());assert sleeve['anchors']==[3,10,17,23,30,37,43,50,57] and sleeve['completedSteps']==[7]
print('Named papers recovered independently:',waist['config']['name'],waist['completedSteps'],'New sleeve',checked(pg),copytitle,sleeve['completedSteps'])
