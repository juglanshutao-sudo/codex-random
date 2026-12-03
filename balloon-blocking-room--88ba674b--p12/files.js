const dataURL=blob=>new Promise((resolve,reject)=>{const reader=new FileReader();reader.onload=()=>resolve(reader.result);reader.onerror=()=>reject(Error('读取失败'));reader.readAsDataURL(blob)});
const decode=url=>new Promise((resolve,reject)=>{const img=new Image();img.onload=()=>resolve(img);img.onerror=()=>reject(Error('页图无法解码'));img.src=url});
async function resource(url){const response=await fetch(url);if(!response.ok)throw Error('无法读取 '+url);return response.blob()}
function download(blob,name){const url=URL.createObjectURL(blob),a=document.createElement('a');a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),12000)}
function fail(text){throw Error(text)}
function check(v,text){if(!v)fail(text)}
function validate(d){
  const word=(s,n)=>typeof s==='string'&&s.length>0&&s.length<=n;
  const num=(v,max,min=0)=>Number.isFinite(v)&&v>=min&&v<=max;
  check(d?.version===1,'工程版本不支持或缺少 version');
  check(Number.isInteger(d.width)&&Number.isInteger(d.height)&&num(d.width,6000,32)&&num(d.height,6000,32)&&d.width*d.height<=16000000,'页图尺寸超出范围');
  check(word(d.title,128)&&['ltr','rtl'].includes(d.direction),'工程标题或读向无效');
  check(typeof d.image==='string'&&/^data:image\/(png|jpeg);base64,[A-Za-z0-9+/=]+$/.test(d.image),'工程缺少内置 PNG/JPEG 页图');
  check(Array.isArray(d.panels)&&d.panels.length>0&&d.panels.length<=40,'分格数须为 1–40');
  check(Array.isArray(d.lines)&&d.lines.length>0&&d.lines.length<=100,'对白数须为 1–100');
  check(Array.isArray(d.zones)&&d.zones.length<=120&&Array.isArray(d.waivers)&&d.waivers.every(v=>word(v,512)),'保护区或人工决定无效');
  check(d.anchors&&typeof d.anchors==='object'&&!Array.isArray(d.anchors),'缺少角色锚点');
  const ids=new Set(),panels=new Set();
  const unique=(v,p)=>{check(typeof v==='string'&&new RegExp('^'+p+'[A-Za-z0-9_-]{1,32}$').test(v)&&!ids.has(v),'编号重复或格式不符 '+v);ids.add(v)};
  function rect(v){return num(v.x,d.width)&&num(v.y,d.height)&&num(v.w,d.width-v.x,1)&&num(v.h,d.height-v.y,1)}
  for(const p of d.panels){unique(p.id,'P');check(word(p.name,60)&&rect(p),'分格数据无效 '+p.id);panels.add(p.id)}
  for(const z of d.zones){unique(z.id,'Z');check(word(z.name,60)&&rect(z)&&panels.has(z.panel),'保护区无效 '+z.id)}
  for(const b of d.lines){
    unique(b.id,'D');check(panels.has(b.panel)&&word(b.speaker,50)&&typeof b.text==='string'&&b.text.length<=2000,'对白归属或字符数无效 '+b.id);
    check(num(b.x,d.width)&&num(b.y,d.height)&&num(b.w,d.width,24)&&num(b.h,d.height,24)&&num(b.size,120,8),'气泡尺寸或位置无效 '+b.id);
    const a=d.anchors[key(b)];check(a&&num(a.x,d.width)&&num(a.y,d.height)&&num(b.dx,d.width-a.x,-a.x)&&num(b.dy,d.height-a.y,-a.y),'缺失或无效角色锚点 '+b.id);
  }
  for(const a of Object.values(d.anchors))check(a&&num(a.x,d.width)&&num(a.y,d.height),'锚点超出页图');
}
async function portable(){return {...doc,image:doc.image.startsWith('data:')?doc.image:await dataURL(await resource(doc.image))}}
function replace(d){doc=d;active=d.lines[0].id;currentPanel=d.lines[0].panel;reading=false;step=0;tool=null;drag=null;render()}
function readError(err){msg('未载入。'+err.message+'。当前工程可继续编辑。')}
$('open').onclick=()=>$('openfile').click();
$('openfile').onchange=async e=>{
  const f=e.target.files[0];e.target.value='';if(!f)return;
  try{check(f.size<=40*1024*1024,'工程超过 40 MB');const d=JSON.parse(await f.text());validate(d);const img=await decode(d.image);check(img.width===d.width&&img.height===d.height,'页图尺寸与工程不一致');replace(d);msg('已重开工程，页图、锚点和对白已恢复。')}
  catch(err){readError(err)}
};
$('save').onclick=async()=>{try{const d=await portable();validate(d);download(new Blob([JSON.stringify(d)],{type:'application/json'}),doc.title+'.letter.json');msg('工程文件已生成，包含原图。')}catch(err){msg('保存失败。'+err.message)}};
const fmt=b=>[b.id,b.panel,b.speaker,b.text.replace(/\\/g,'\\\\').replace(/\n/g,'\\n')].join(' | ');
function newLine(id,p,speaker,text,i){
  return {id,panel:p.id,speaker,text,x:Math.round(p.x+p.w*(.3+(i%2)*.4)),y:Math.round(p.y+p.h*(.2+(i%3)*.17)),w:Math.max(24,Math.min(doc.width,Math.round(p.w*.36))),h:Math.max(24,Math.min(doc.height,Math.round(p.h*.2))),size:Math.max(8,Math.min(38,Math.round(p.w*.035))),dx:0,dy:0};
}
function parseScript(raw){
  const ids=new Set(),anchors={...doc.anchors};
  const lines=raw.split(/\r?\n/).filter(l=>l.trim()).map((line,i)=>{
    const [id,pid,speaker,...tail]=line.split('|').map(s=>s.trim()),text=tail.join('|').replace(/\\(n|\\)/g,(_,v)=>v==='n'?'\n':'\\');
    const p=doc.panels.find(p=>p.id===pid);
    check(/^D[A-Za-z0-9_-]{1,32}$/.test(id)&&!ids.has(id)&&p&&speaker&&speaker.length<=50&&tail.length&&text.length<=2000,'台本第 '+(i+1)+' 行的编号、分格、角色或文本无效');ids.add(id);
    const old=doc.lines.find(b=>b.id===id),b=old&&old.panel===pid?{...old,speaker,text}:newLine(id,p,speaker,text,i);
    if(!anchors[key(b)])anchors[key(b)]={x:Math.round(p.x+p.w/2),y:Math.round(p.y+p.h*.73)};
    if(old&&old.speaker!==speaker)b.dx=b.dy=0;
    return b;
  });check(lines.length>0&&lines.length<=100,'每页须有 1–100 句对白');
  return {lines,anchors};
}
$('source').onclick=()=>{
  sheet('台本与页图','<label>工程名<input id="book" type="text" maxlength="128"></label><label>逐行台本<textarea id="raw" rows="8" spellcheck="false"></textarea></label><p>每行填写「对白编号 | 分格编号 | 角色 | 台词」。沿用编号可保留落位。可用分格 '+esc(doc.panels.map(p=>p.id).join('、'))+'。</p><button class="primary" id="apply">应用台本</button><hr><label>以 PNG / JPEG 新建单页工程<input id="artfile" type="file" accept="image/png,image/jpeg"></label><p>载入后从一格、一句开始。要保留当前页，请先保存工程。</p><div id="error" role="status" class="notice"></div>');
  $('raw').value=doc.lines.map(fmt).join('\n');$('book').value=doc.title;
  $('apply').onclick=()=>{try{const changed=parseScript($('raw').value);Object.assign(doc,changed);doc.title=$('book').value.trim()||doc.title;const b=selected()||doc.lines[0];$('modal').close();choose(b);msg('台本已应用。')}catch(err){$('error').textContent=err.message}};
  $('artfile').onchange=async e=>{try{
    const f=e.target.files[0];if(!f)return;check(['image/png','image/jpeg'].includes(f.type)&&f.size<=20*1024*1024,'需要 20 MB 内的 PNG/JPEG');
    const image=await dataURL(f),im=await decode(image),w=im.width,h=im.height;
    check(w>=32&&h>=32&&w<=6000&&h<=6000&&w*h<=16000000,'页图须在 32–6000 px 以内且不超过 1600 万像素');
    const p={id:'P1',name:'第一格',x:0,y:0,w,h},b={id:'D01',panel:'P1',speaker:'角色',text:'新对白',x:w/2,y:h*.25,w:Math.max(24,w*.35),h:Math.max(24,h*.15),size:Math.max(8,Math.min(38,Math.round(h*.04))),dx:0,dy:0};
    const d={version:1,title:f.name.replace(/\.(png|jpe?g)$/i,'').slice(0,128)||'新页',width:w,height:h,image,lines:[b],panels:[p],anchors:{'P1-角色':{x:w/2,y:h*.7}},zones:[],direction:'ltr',waivers:[]};validate(d);$('modal').close();replace(d);msg('页图已载入。请标注分格并填写台本。')
  }catch(err){$('error').textContent=err.message}}
};
let fontRequest,licenseRequest;
async function layer(){
  if(!fontRequest)fontRequest=resource('assets/letter-sc.woff').then(dataURL).catch(e=>{fontRequest=null;throw e});
  if(!licenseRequest)licenseRequest=resource('assets/FONT-LICENSE.txt').then(b=>b.text()).catch(e=>{licenseRequest=null;throw e});
  const [data,license]=await Promise.all([fontRequest,licenseRequest]);
  return '<svg xmlns="http://www.w3.org/2000/svg" width="'+doc.width+'" height="'+doc.height+'" viewBox="0 0 '+doc.width+' '+doc.height+'"><title>'+esc(doc.title)+ ' · 对白层</title><metadata>'+esc(license)+'</metadata><style>@font-face{font-family:LetterSC;src:url('+data+') format("woff")}</style>'+readingOrder().map(b=>balloon(b)).join('')+'</svg>';
}
$('exports').onclick=()=>{
  sheet('导出当前页','<p>透明 SVG 保留台词编号、可编辑文本及分行。PNG 将字层叠在原尺寸页图上。</p><p>内嵌 Noto Sans CJK SC 常用字子集，字号单位为页图像素。生僻字使用设备字体。</p><div class="row"><button class="primary" id="svgout">透明 SVG 字层</button><button id="pngout">PNG 合成校样</button></div><p id="exportstatus" class="notice" role="status"></p>');
  for(const id of ['svgout','pngout'])$(id).onclick=async()=>{
    try{check(!issues.some(w=>w.kind==='溢出'),'有未排入的文字，请在检查提示中定位并调整');
      const hidden=issues.find(w=>w.kind==='遮字' && !doc.waivers.includes(w.token));
      check(!hidden,hidden?.msg+' 请先在检查中定位或确认保留。');
      const svg=await layer(),blob=new Blob([svg],{type:'image/svg+xml'});
      if(id==='svgout')download(blob,doc.title+'-对白.svg');
      else{
        const canvas=document.createElement('canvas');canvas.width=doc.width;canvas.height=doc.height;
        const c=canvas.getContext('2d');c.drawImage(await decode(doc.image),0,0);
        const url=URL.createObjectURL(blob);try{c.drawImage(await decode(url),0,0)}finally{URL.revokeObjectURL(url)}
        const png=await new Promise(resolve=>canvas.toBlob(resolve,'image/png'));check(png,'PNG 编码失败');download(png,doc.title+'-校样.png');
      }$('modal').close();msg('已导出 '+(id==='svgout'?'透明 SVG 字层。':'PNG 合成校样。'))
    }catch(err){$('exportstatus').textContent=err.message}
  };
};
document.fonts.load('16px LetterSC','雾').then(()=>render()).catch(()=>msg('字库加载失败，请通过本地 HTTP 入口打开工程。'));
render();
