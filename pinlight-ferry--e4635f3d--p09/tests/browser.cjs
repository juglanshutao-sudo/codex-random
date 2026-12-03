const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const fs=require('node:fs'),path=require('node:path'),os=require('node:os');
const http=require('node:http');
const root=path.resolve(__dirname,'..'), dir=process.argv[2]?path.resolve(process.argv[2]):fs.mkdtempSync(path.join(os.tmpdir(),'pinlight-check-'));
fs.mkdirSync(dir,{recursive:true});
(async()=>{
 const server=http.createServer((req,res)=>{
   const names={'/':'index.html','/style.css':'style.css','/studio.js':'studio.js','/score.js':'score.js','/optics.js':'optics.js'};
   const file=names[req.url];if(!file){res.writeHead(404).end();return;}
   res.setHeader('Content-Type',file.endsWith('.js')?'text/javascript':file.endsWith('.css')?'text/css':'text/html;charset=utf-8');
   res.end(fs.readFileSync(path.join(root,file)));
 });
 await new Promise(resolve=>server.listen(0,'127.0.0.1',resolve));
 const browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH||'/usr/bin/chromium',args:['--no-sandbox']});
 try{
 const page=await browser.newPage({viewport:{width:1280,height:950},deviceScaleFactor:1});
 const errors=[];page.on('pageerror',e=>errors.push(e.message));
 await page.goto('http://127.0.0.1:'+server.address().port+'/');
 const $=x=>page.locator('#'+x);
 await page.screenshot({path:path.join(dir,'desktop.png'),fullPage:true});
 for(let i=0;i<3;i++){
   await page.locator('.chapter').nth(i).click();
   if(i===2)await $('seek').fill('30');
   await $('plate').screenshot({path:path.join(dir,'act-'+(i+1)+'.png')});
 }
 await page.locator('.chapter').first().click();
 const original=await page.evaluate(()=>Studio.project().heights);
 await $('reverse').click();
 assert.equal(await $('azValue').textContent(),'312°');
 assert.equal(await page.evaluate(()=>Studio.project().heights),original);
 await $('toolTab').click();await $('plate').focus();
 await page.keyboard.press('ArrowLeft');await page.keyboard.press('Enter');
 assert.notEqual(await page.evaluate(()=>Studio.project().heights),original);
 await $('undo').click();assert.equal(await page.evaluate(()=>Studio.project().heights),original);
 await $('redo').click();const box=await $('plate').boundingBox();
 await page.mouse.move(box.x+box.width*.55,box.y+box.height*.83);await page.mouse.down();
 await page.mouse.move(box.x+box.width*.72,box.y+box.height*.85,{steps:7});await page.mouse.up();
 const edited=await page.evaluate(()=>Studio.project());
 assert.equal(edited.events.length,3);
 async function download(button,name){
   const pending=page.waitForEvent('download');await $(button).click();
   await (await pending).saveAs(path.join(dir,name));
 }
 await download('save','example.pin.json');await download('pair','diptych.png');
 await $('file').setInputFiles({name:'broken.json',mimeType:'application/json',buffer:Buffer.from('{"version":33}')});
 await page.waitForFunction(()=>document.querySelector('#status').textContent.includes('失败'));
 assert.deepEqual(await page.evaluate(()=>Studio.project()),edited);
 await page.reload();await $('file').setInputFiles(path.join(dir,'example.pin.json'));
 await page.waitForFunction(()=>document.querySelector('#status').textContent.includes('已打开'));
 assert.deepEqual(await page.evaluate(()=>Studio.project()),edited);
 await download('pair','reopened.png');
 assert.deepEqual(fs.readFileSync(path.join(dir,'reopened.png')),fs.readFileSync(path.join(dir,'diptych.png')));
 fs.unlinkSync(path.join(dir,'reopened.png'));
 // Exercise the real requestAnimationFrame transport. Virtual time advances the 36-second clock.
 await page.clock.install();await $('play').click();
 for(const [delta,act] of [[12200,1],[12000,2],[12200,2]]){
   await page.clock.fastForward(delta);
   assert.equal(await page.locator('.chapter').nth(act).getAttribute('aria-current'),'true');
 }
 assert.equal(await $('clock').textContent(),'00:36.0');assert.equal(await $('playText').textContent(),'重映');
 await $('play').click();await page.clock.fastForward(300);await $('play').click();
 assert.match(await $('clock').textContent(),/^00:00[.]/);
 const mobile=await browser.newPage({viewport:{width:390,height:844},isMobile:true,hasTouch:true,deviceScaleFactor:1,reducedMotion:'reduce'});
 await mobile.goto(page.url());await mobile.screenshot({path:path.join(dir,'mobile.png'),fullPage:true});
 assert.equal(await mobile.evaluate(()=>document.documentElement.scrollWidth>innerWidth),false);
 await mobile.locator('#toolTab').tap();await mobile.locator('#plate').tap();
 assert.equal(await mobile.evaluate(()=>Studio.project().events.length),1);
 assert.deepEqual(errors,[]);
 console.log('3 panels, both lamp directions, keyboard/pointer/touch stamps, undo/redo, file recovery, reopened PNG byte equality, 36 s playback and replay; no page errors or mobile overflow.');
 console.log('Browser',await browser.version(),'Playwright',require('playwright/package.json').version);
 }finally{await browser.close();server.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
