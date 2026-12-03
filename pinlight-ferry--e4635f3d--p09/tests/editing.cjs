const {chromium}=require('playwright'), assert=require('node:assert/strict');
const fs=require('node:fs'),path=require('node:path'),os=require('node:os');
const root=path.resolve(__dirname,'..');
const out=process.argv[2]||fs.mkdtempSync(path.join(os.tmpdir(),'last-ferry-edit-'));
fs.mkdirSync(out,{recursive:true});
(async()=>{
  const browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH||'/usr/bin/chromium',args:['--no-sandbox']});
  try{
    const page=await browser.newPage({viewport:{width:1440,height:810}});
    await page.setContent(fs.readFileSync(path.join(root,'index.html'),'utf8').replace(/<script src="[^"]+"><\/script>/g,'').replace(/<link rel="stylesheet"[^>]+>/,''));
    await page.addStyleTag({path:path.join(root,'style.css')});
    for(const f of ['optics.js','score.js','studio.js'])await page.addScriptTag({path:path.join(root,f)});
    const $=id=>page.locator('#'+id);
    async function set(id,value){
      await $(id).evaluate((el,v)=>{el.value=v;el.dispatchEvent(new Event('input'));if(el.id!=='seek')el.dispatchEvent(new Event('change'));},value);
    }
    async function frame(){return page.evaluate(()=>Studio.project());}
    await set('seek',4);await set('az',170);
    await set('seek',20);await set('az',230);await set('el',58);
    await set('seek',12);
    assert.equal(await $('az').inputValue(),'200');assert.equal(await $('el').inputValue(),'45');
    await set('seek',19.9);assert.equal(await $('el').inputValue(),'58');
    await $('undo').click();await set('seek',12);assert.equal(await $('el').inputValue(),'32');
    await $('redo').click();assert.equal(await $('el').inputValue(),'45');
    console.log('t=12: 200°/45°, t=19.9: elevation 58°; undo 32°, redo 45°.');
    await $('toolTab').click();
    await set('radius',2);
    for(const [at,x,y] of [[2,84,62],[10,89,61],[18,94,60],[29.5,99,59]]){
      await set('seek',at);
      const rect=await $('plate').boundingBox();
      await $('plate').click({position:{x:(x+.5)/128*rect.width,y:(y+.5)/80*rect.height}});
    }
    assert.equal(await $('clock').textContent(),'00:29.5');
    await $('editSelect').selectOption('10');assert.equal((await frame()).time,10);
    await $('editSelect').selectOption('29.5');assert.equal((await frame()).time,29.5);
    assert.equal(await $('markers').locator('i').count(),6);
    await page.mouse.move(0,0);await $('editSelect').focus();
    const revised=await frame();
    for(const [id,file] of [['save','edited.pin.json'],['pair','edited-pair.png']]){
      const wait=page.waitForEvent('download');await $(id).click();await (await wait).saveAs(path.join(out,file));
    }
    assert.deepEqual(JSON.parse(fs.readFileSync(path.join(out,'edited.pin.json'),'utf8')),revised);
    await $('file').setInputFiles(path.join(out,'edited.pin.json'));
    await page.waitForFunction(()=>document.querySelector('#status').textContent.includes('已打开'));
    assert.deepEqual(await frame(),revised);
    await $('editSelect').focus();await page.evaluate(()=>window.scrollTo(0,0));
    await page.screenshot({path:path.join(out,'edited-desktop.png')});
    await page.setViewportSize({width:390,height:844});await page.screenshot({path:path.join(out,'edited-mobile.png')});
    await page.clock.install();await $('restart').click();await page.clock.fastForward(1000);
    assert((await frame()).time<2);assert.equal((await frame()).events.length,7);
    await $('play').click();
    console.log('6 distinct marked instants / 7 undo steps; jumped 29.5 → 10 → 29.5, replayed modified score from zero.');
    const change=await page.evaluate(()=>{
      const pins=[[7,58],[23,57],[37,56],[49,55],[59,54]];
      return [21,22.9,24,25.7,28,31.9].map(t=>{
        const h=Score.image(t),lamp=Score.lamp(t);
        const keep=pins.map(([x,y])=>h[y*128+x]);
        return {t,lamp,keep,vertical:Optics.projection(keep[0],lamp.az,lamp.el)[1]};
      });
    });
    for(const sample of change)assert.deepEqual(sample.keep,[12,11,10,9,8]);
    assert(change[0].vertical < -7);assert(change[4].vertical > 13);
    console.log('Fixed feet across the turn:',JSON.stringify(change));
    const legacy=path.join(__dirname,'legacy-at-25.5.json');
    await $('file').setInputFiles(legacy);await page.waitForFunction(()=>Studio.project().score===Score.legacy);
    assert.deepEqual(await frame(),JSON.parse(fs.readFileSync(legacy,'utf8')));
    console.log('Imported V1 at 25.5 s; legacy score, events, pin snapshot preserved.');
  }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
