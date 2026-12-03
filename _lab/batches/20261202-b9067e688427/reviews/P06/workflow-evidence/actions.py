def configure(old,target,method,edges,motifs,name):
 if not pg.locator('#settings').evaluate('(e)=>e.open'):pg.locator('summary').click()
 for k,v in [('old',old),('target',target),('edges',edges),('motifs',motifs),('name',name)]:pg.locator('#'+k).fill(str(v))
 pg.locator('label:has([value="'+method+'"])').click();pg.locator('form button').click()
configure(60,69,'M1',0,'','Published 60 to 69')
save(pg,'#export','published-row.json')
d=json.loads((out/'published-row.json').read_text());log('Published flat M1 case',d['consumed'],d['produced'],d['anchors']);assert d['anchors']==[3,10,17,23,30,37,43,50,57]
for meth,target in [('k2tog',21),('kfb',27),('M1',27)]:
 configure(24,target,meth,1,'6-9,15-18','Protected cable '+meth)
 save(pg,'#export',meth+'.json');d=json.loads((out/(meth+'.json')).read_text());prot={1,24,*range(6,10),*range(15,19)}
 assert (d['consumed'],d['produced'])==(24,target)
 assert all(len(d['oldToNew'][k-1])==1 for k in prot)
 assert all(not prot.intersection(u['inputs']) for u in d['units'] if u['type']==meth)
 if meth=='M1':assert all(a not in prot and a+1 not in prot for a in d['anchors'])
 log('Protected',meth,d['consumed'],d['produced'],d['anchors'])
configure(8,7,'k2tog',1,'3,5,7','Impossible')
assert pg.locator('#save').is_disabled();log('Rejected input',txt(pg,'#error'))
configure(24,21,'k2tog',1,'6-9,15-18','Waist')
pg.locator('#save').click();pg.locator('#steps input').nth(0).check();pg.reload();assert pg.locator('#steps input:checked').count()==1
pg.pdf(path=out/'waist.pdf',format='A4',print_background=True);log('After save/reload',txt(pg,'#sheetName'),txt(pg,'#progress'))
old=ctx.new_page();old.goto(url);assert txt(old,'#sheetName')=='Waist'
configure(60,69,'M1',0,'','New sleeve');pg.locator('#save').click()
old.locator('#steps input').nth(1).check()
pg.reload();log('After another tab checked old row',txt(pg,'#sheetName'),txt(pg,'#progress'));assert txt(pg,'#sheetName')=='Waist'
pg.screenshot(path=out/'overwritten.png')
