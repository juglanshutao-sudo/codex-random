const {chromium}=require('playwright');
const path=require('node:path'), fs=require('node:fs'), os=require('node:os'), assert=require('node:assert/strict');
const http=require('node:http');
(async()=>{
 const root=path.resolve(__dirname,'..'),dir=process.argv[2]?path.resolve(process.argv[2]):fs.mkdtempSync(path.join(os.tmpdir(),'dart-atlas-'));
 fs.mkdirSync(dir,{recursive:true});
 const server=http.createServer((req,res)=>{
  const file=req.url==='/review.svg'?path.join(dir,'shoulder.svg'):path.join(root,path.basename(req.url));
  const types={'.html':'text/html','.js':'text/javascript','.css':'text/css','.svg':'image/svg+xml'};
  if(!fs.existsSync(file)||!fs.statSync(file).isFile()){res.writeHead(404);res.end();return;}
  res.setHeader('Content-Type',types[path.extname(file)]||'application/octet-stream');fs.createReadStream(file).pipe(res);
 });
 await new Promise(done=>server.listen(0,'127.0.0.1',done));server.unref();
 const url='http://127.0.0.1:'+server.address().port;
 const browser=await chromium.launch({executablePath:process.env.CHROMIUM||'/usr/bin/chromium',args:['--no-sandbox','--disable-dev-shm-usage']});
 try{
 const p=await browser.newPage({viewport:{width:1280,height:880}}),errors=[];p.on('pageerror',e=>errors.push(e.message));

 await p.goto(url+'/index.html');await p.evaluate(()=>document.fonts.ready);
 await p.selectOption('#fold','fixed');assert.equal(await p.locator('#foldproof').isVisible(),true);
 await p.screenshot({path:path.join(dir,'desktop.png'),fullPage:true});
 const sourceWidth=await p.locator('#width').textContent();
 await p.selectOption('#edge','3');await p.fill('#offset','18');await p.press('#offset','Enter');
 await p.click('#edit');await p.fill('#px','107');await p.fill('#name','验证 · 肩省');await p.click('#apply');
 assert.equal(await p.locator('#editor').evaluate(e=>e.open),false);
 const jsonPromise=p.waitForEvent('download');await p.click('#save');await(await jsonPromise).saveAs(path.join(dir,'roundtrip.dart.json'));
 const json=JSON.parse(fs.readFileSync(path.join(dir,'roundtrip.dart.json')));
 assert.equal(json.fold,'fixed');assert.equal(json.target.edge,3);assert.equal(json.backoff,18);assert.deepEqual(json.apex,[107,204]);
 await p.reload();assert.equal(await p.inputValue('#edge'),'3');assert.equal(await p.inputValue('#offset'),'18');
 await p.setInputFiles('#file',{name:'bad.json',mimeType:'application/json',buffer:Buffer.from('{bad')});
 await p.waitForFunction(()=>document.querySelector('#notice').classList.contains('error'));
 assert.equal(await p.inputValue('#edge'),'3');
 await p.setInputFiles('#file',path.join(root,'examples/front-bodice.dart.json'));
 await p.waitForFunction(()=>document.querySelector('#edge').value==='5');assert.equal(await p.inputValue('#fold'),'straight');
 await p.setInputFiles('#file',path.join(dir,'roundtrip.dart.json'));await p.waitForFunction(()=>document.querySelector('#edge').value==='3');
 assert.equal(await p.inputValue('#fold'),'fixed');
 await p.fill('#offset','9999');await p.press('#offset','Enter');
 assert.match(await p.locator('#notice').textContent(),/退省尖/);assert.equal(await p.inputValue('#offset'),'18');
 await p.click('[data-mode="result"]');await p.screenshot({path:path.join(dir,'shoulder.png'),fullPage:true});
 const s=p.waitForEvent('download');await p.click('#svg');await(await s).saveAs(path.join(dir,'shoulder.svg'));
 const raw=fs.readFileSync(path.join(dir,'shoulder.svg'),'utf8');assert.ok(raw.includes('mm"'));assert.ok(raw.includes('50 mm'));assert.ok(raw.includes('已修顺 · 折向固定片'));
 const svg=await browser.newPage();await svg.goto(url+'/review.svg');assert.equal(await svg.locator('parsererror').count(),0);const printed=await svg.locator('g[transform] path[stroke="#173d35"]').getAttribute('d');
 const g=require('../geometry.js'),expected=g.path(g.solve(json).final)+'Z',coords=/[-+]?(?:[0-9]*[.])?[0-9]+(?:e[-+]?[0-9]+)?/ig;
 assert.equal(printed.replace(coords,'#'),expected.replace(coords,'#'));
 const actualCoords=printed.match(coords).map(Number),expectedCoords=expected.match(coords).map(Number);
 const maxExportError=Math.max(...actualCoords.map((n,i)=>Math.abs(n-expectedCoords[i])));assert.ok(maxExportError<1e-8);
 await svg.close();
 const sheetCount=await p.locator('.sheet').count();await p.evaluate(()=>{window.print=()=>{window.printRequested=true;};});await p.click('#print');assert.ok(await p.evaluate(()=>window.printRequested));
 await p.pdf({path:path.join(dir,'shoulder-a4.pdf'),preferCSSPageSize:true,printBackground:true});
 await p.setViewportSize({width:390,height:844});await p.setInputFiles('#file',path.join(root,'examples/front-bodice.dart.json'));
 await p.waitForFunction(()=>document.querySelector('#edge').value==='5');await p.click('[data-mode="overlay"]');
 const target=await p.locator('[data-edge="4"]').evaluate(e=>{const q=e.getPointAtLength(e.getTotalLength()*.6).matrixTransform(e.getScreenCTM());return [q.x,q.y]});
 await p.mouse.click(...target);assert.equal(await p.inputValue('#edge'),'4');
 await p.locator('#fraction').focus();await p.keyboard.press('ArrowRight');await p.locator('#fraction').blur();
 await p.selectOption('#fold','moving');assert.equal(await p.inputValue('#fold'),'moving');
 const labels=await p.locator('.pattern-label text').evaluateAll(nodes=>nodes.map(e=>{
   const fontPx=parseFloat(getComputedStyle(e).fontSize)*e.getScreenCTM().a;
   const b=e.getBoundingClientRect();return {name:e.textContent,fontPx,onscreen:b.left>=0&&b.right<=innerWidth};
 }));
 assert.equal(labels.length,4);assert.ok(labels.every(x=>x.onscreen&&x.fontPx>=12.4));
 assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),true);
 await p.screenshot({path:path.join(dir,'mobile.png'),fullPage:true});assert.deepEqual(errors,[]);
 console.log(JSON.stringify({browser:await browser.version(),default_opening:sourceWidth,desktopSaveReloadImport:true,malformedPreserved:true,invalidSetbackRestored:true,mobileEdgeTap:true,keyboardSlider:true,labels,foldDirectionPersisted:true,reopenedMaxSVGCoordErrorMm:maxExportError,svgReopened:true,a4Sheets:sheetCount,errors},null,2));
 }finally{await browser.close();server.close();}
})().catch(e=>{console.error(e);process.exitCode=1});
