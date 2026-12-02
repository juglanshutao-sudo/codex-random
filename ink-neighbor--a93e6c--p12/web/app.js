'use strict';
const model = window.INK;
const byId = id => document.getElementById(id);
const put = (id, value) => { byId(id).textContent = value; };
const pct = value => (value * 100).toFixed(1) + '%';

function classify(pixels) {
  const logits = model.weights.map((w, k) => w.reduce((total, a, i) => total + a * pixels[i], model.bias[k]) / model.temp);
  const peak = Math.max(...logits);
  const exp = logits.map(v => Math.exp(v - peak));
  const conf = 1 / exp.reduce((s, n) => s+n, 0);
  const guess = logits.indexOf(peak);
  const ranked = model.trainPixels.map((ex, i) => {
    const distance = Math.sqrt(ex.reduce((s, a, j) => s + (a/16 - pixels[j])**2, 0));
    return {distance, id:model.trainIds[i], label:model.labels[i], pixels:ex};
  }).sort((a,b) => a.distance-b.distance || a.id-b.id);
  const nearest = ranked[0].distance;
  const reasons = [];
  if (Math.max(...pixels)-Math.min(...pixels) < 1/16) reasons.push('The image has no usable ink contrast.');
  if (conf < model.cutoff) reasons.push('Score falls below the ' + pct(model.cutoff) + ' cutoff.');
  if (nearest > model.radius) reasons.push('Closest training image exceeds the ' + model.radius.toFixed(3) + ' distance limit.');
  return {guess, conf, nearest, ranked:ranked.slice(0,5), reasons, accepted:!reasons.length};
}

function paint(canvas, pixels) {
  const ctx = canvas.getContext('2d');
  const side = canvas.width/8;
  for (let i=0; i<64; i++) {
    const t = Math.max(0, Math.min(1, pixels[i]));
    const ramp = [29,48,41].map((v,k) => Math.round(v+t*([227,237,191][k]-v)));
    ctx.fillStyle = 'rgb(' + ramp.join(',') + ')';
    ctx.fillRect(i%8*side, Math.floor(i/8)*side, side, side);
  }
}
function deform(original, kind) {
  if(kind === 'clean') return original.slice();
  const lookup = (y,x) => (x>=0 && x<8 && y>=0 && y<8) ? original[y*8+x] : 0;
  if(kind === 'right 1 px' || kind === 'down 1 px') {
    return original.map((_,i) => lookup(Math.floor(i/8) - Number(kind==='down 1 px'), i%8 - Number(kind==='right 1 px')));
  }
  const a=(kind==='rotate +15°' ? 15 : -15)*Math.PI/180;
  const c=Math.cos(a), s=Math.sin(a);
  return original.map((_,i) => {
    const y=Math.floor(i/8)-3.5, x=i%8-3.5;
    const sy=c*y+s*x+3.5, sx=-s*y+c*x+3.5;
    const iy=Math.floor(sy), ix=Math.floor(sx), fy=sy-iy, fx=sx-ix;
    return (1-fy)*((1-fx)*lookup(iy,ix)+fx*lookup(iy,ix+1))+
      fy*((1-fx)*lookup(iy+1,ix)+fx*lookup(iy+1,ix+1));
  });
}

function markPixel(canvas, i) {
  const side=canvas.width/8, x=(i%8)*side, y=Math.floor(i/8)*side;
  const ctx=canvas.getContext('2d');
  ctx.strokeStyle='#20291f'; ctx.lineWidth=5; ctx.strokeRect(x+3,y+3,side-6,side-6);
  ctx.strokeStyle='#ff9c59'; ctx.lineWidth=3; ctx.strokeRect(x+3,y+3,side-6,side-6);
}

const comparison = window.COMPARE;
let currentInspection;
function display(originalRecord) {
  const original = originalRecord.id === undefined ? originalRecord.pixels : comparison.originals[originalRecord.id];
  const kind = byId('condition').value;
  const record = {...originalRecord, pixels:deform(original,kind)};
  const r = classify(record.pixels);
  paint(byId('query'), record.pixels);
  put('source', record.id === undefined ? 'Local image · ' + record.name : 'Held-out image #' + record.id);
  put('guess', r.guess);
  put('truth', record.truth === undefined ? 'Reference label unknown' : 'Reference label ' + record.truth);
  put('status', r.accepted ? 'Accepted' : 'Held for review');
  byId('status').classList.toggle('held', !r.accepted);
  put('confidence', pct(r.conf));
  put('distance', r.nearest.toFixed(3));
  put('score-rule', 'Min ' + (100*model.cutoff).toFixed(2) + '% · ' + (r.conf >= model.cutoff ? 'pass' : 'hold'));
  put('distance-rule', 'Max ' + model.radius.toFixed(3) + ' · ' + (r.nearest <= model.radius ? 'pass' : 'hold'));
  put('pixel-caption','normalized pixels');
  byId('query').setAttribute('aria-label','Input digit in its 8 by 8 grid');
  let contribution=null;
  const mismatch = record.truth !== undefined && record.truth !== r.guess;
  const acceptedReason = mismatch
    ? 'Both thresholds pass, yet the label disagrees. This is an accepted error.'
    : 'Score and distance both pass the calibration thresholds.';
  let explanation = r.accepted ? acceptedReason : r.reasons.join(' ');
  if (mismatch) {
    const truth = record.truth;
    const support = record.pixels.map((p,i) => (model.weights[r.guess][i]-model.weights[truth][i])*p);
    const best = support.indexOf(Math.max(...support));
    const gap = support.reduce((a,b)=>a+b, model.bias[r.guess]-model.bias[truth]);
    contribution={row:Math.floor(best/8)+1, column:best%8+1, value:support[best], net:gap,
                  leading:r.guess, reference:truth};
    markPixel(byId('query'),best);
    const location='Row '+contribution.row+', col '+contribution.column;
    put('pixel-caption',location+' marked');
    byId('query').setAttribute('aria-label','Input digit; '+location+' marked for its logit contribution');
    explanation += ' Row ' + (Math.floor(best/8)+1) + ', col ' + (best%8+1) +
      ' adds ' + support[best].toFixed(2) + ' to the raw logit gap for ' + r.guess + ' over ' +
      truth + ' (net gap ' + gap.toFixed(2) + ').';
  }
  put('reason', explanation);
  byId('neighbors').replaceChildren(...r.ranked.map((item,n) => {
    const el = document.createElement('div');
    el.className = 'neighbor';
    const cv = document.createElement('canvas');
    cv.width = cv.height = 64;
    cv.setAttribute('aria-label','Training digit '+item.label);
    cv.setAttribute('role','img');
    paint(cv, item.pixels.map(v=>v/16));
    const info = document.createElement('div');
    const rank = document.createElement('span'), digit = document.createElement('b'), dist = document.createElement('small');
    rank.className = 'rank'; rank.textContent = '#' + item.id;
    digit.textContent = 'Digit ' + item.label;
    dist.textContent = 'd ' + item.distance.toFixed(3);
    info.append(rank, digit, dist); el.append(cv, info);
    return el;
  }));
  const first = r.ranked[0];
  put('nn-verdict', 'Digit '+first.label+' from training image #'+first.id+' · '+
    (first.label===r.guess ? 'agrees with linear model' : 'disagrees with linear model')+'.');
  currentInspection = {schema:'ink-neighbor/3', source:originalRecord.id ?? null,
    filename:originalRecord.id === undefined ? originalRecord.name : null,
    truth:record.truth ?? null, transform:kind, originalPixels:original, inputPixels:record.pixels,
    linear:{guess:r.guess, score:r.conf, accepted:r.accepted, reasons:r.reasons,
            minimumScore:model.cutoff, maximumDistance:model.radius, contribution},
    nearestNeighbor:{guess:first.label, id:first.id, distance:first.distance},
    nearestFive:r.ranked.map(({id,label,distance}) => ({id,label,distance}))};
  renderComparison();
  const matches = r.ranked.filter(item=>item.label===r.guess).length;
  put('agreement', matches + ' of 5 nearest examples carry the model’s leading label. The linear classifier uses all 64 pixels.');
}

const select = byId('cases');
const records = [...model.cases, comparison.extra];
Object.keys(model.metrics).forEach(k=>byId('condition').add(new Option(k,k)));
records.forEach((entry, i) => select.add(new Option(entry.name, String(i))));
let uploaded, revision = 0;
select.addEventListener('change', () => {
  revision++;
  put('feedback', '');
  const selected = select.value === 'upload' ? uploaded : records[Number(select.value)];
  byId('condition').value=selected.kind || 'clean';
  display(selected);
});
for (const [condition, m] of Object.entries(model.metrics)) {
  const row = document.createElement('tr');
  const cells = [condition, m.wrong+' / '+m.n, m.accepted+' / '+m.n,
    m.accepted_wrong+' / '+m.accepted+' ('+pct(m.selective_error)+')', m.one_nn_wrong+' / '+m.n];
  for (const v of cells) {
    const td = document.createElement('td'); td.textContent=v; row.append(td);
  }
  byId('report').append(row);
}
function renderComparison() {
  const key=byId('policy').value, limit=comparison.limits[key];
  const r=currentInspection, kind=r.transform;
  const sharedAccepted=limit===null || r.nearestNeighbor.distance<=limit;
  r.sharedPolicy={calibrationPercentile:key, maximumDistance:limit, accepted:sharedAccepted};
  put('shared-limit', limit===null ? 'No distance limit' : 'Distance ≤ '+limit.toFixed(3));
  put('live-pair','Current image · '+(sharedAccepted ? 'both answer' : 'both held')+
    ' under this common distance rule. Linear leads with '+r.linear.guess+'; nearest neighbor leads with '+r.nearestNeighbor.guess+'.');
  const body=byId('paired'); body.replaceChildren();
  for(const [condition,group] of Object.entries(comparison.results)) {
    const item=group[key], row=document.createElement('tr');
    if(condition===kind) row.className='current';
    const ratio = n => item.answered ? n+' / '+item.answered+' ('+pct(n/item.answered)+')' : '0 / 0';
    [condition,item.answered+' / '+item.n,ratio(item.linear_wrong),ratio(item.nn_wrong)].forEach(v=>{
      const td=document.createElement('td');td.textContent=v;row.append(td);
    });
    body.append(row);
  }
  const counts=comparison.results[kind][key];
  put('paired-note',kind+' · Of the '+counts.answered+' answered, '+counts.nn_only_correct+
    ' were correct only with 1-NN, '+counts.linear_only_correct+' only with the linear model, and '+
    counts.both_wrong+' were wrong with both.');
}
byId('condition').addEventListener('change',()=>{
  revision++;
  display(select.value==='upload' ? uploaded : records[Number(select.value)]);
});
byId('policy').addEventListener('change',renderComparison);
byId('save').addEventListener('click',()=>{
  const file=new Blob([JSON.stringify(currentInspection,null,2)+'\n'],{type:'application/json'});
  const link=document.createElement('a'), url=URL.createObjectURL(file);
  link.href=url;link.download='ink-inspection.json';link.click();
  setTimeout(()=>URL.revokeObjectURL(url),1000);
});
display(model.cases[0]);

async function readPixels(file) {
  if (!['image/png','image/jpeg','image/webp'].includes(file.type)) throw Error('Choose a PNG, JPEG or WebP file.');
  if (file.size > 8000000) throw Error('Choose an image smaller than 8 MB.');
  const bitmap = await createImageBitmap(file);
  try {
    const w = bitmap.width, h = bitmap.height;
    if (Math.max(w,h)>4096) throw Error('Choose an image at most 4096 pixels per side.');
    const canvas = document.createElement('canvas');
    const s = 256; canvas.width = canvas.height = s;
    const ctx = canvas.getContext('2d', {willReadFrequently:true});
    ctx.fillStyle = 'white'; ctx.fillRect(0,0,s,s);
    ctx.imageSmoothingEnabled = false;
    const scale=s/Math.max(w,h), iw=Math.max(1,Math.round(w*scale)), ih=Math.max(1,Math.round(h*scale));
    const left=Math.floor((s-iw)/2), top=Math.floor((s-ih)/2);
    ctx.drawImage(bitmap,left,top,iw,ih);
    const bytes=ctx.getImageData(0,0,s,s).data;
    const gray=(xx,yy) => {
      const i=(yy*s+xx)*4;
      return (.2126*bytes[i]+.7152*bytes[i+1]+.0722*bytes[i+2])/255;
    };
    const edge=[];
    for(let i=0;i<iw;i++) edge.push(gray(left+i,top),gray(left+i,top+ih-1));
    for(let i=0;i<ih;i++) edge.push(gray(left,top+i),gray(left+iw-1,top+i));
    edge.sort((a,b)=>a-b);
    const darkInk=edge[Math.floor(edge.length/2)]>.5;
    const pixels = Array(64).fill(0);
    for(let yy=top;yy<top+ih;yy++) for(let xx=left;xx<left+iw;xx++) {
      const level=gray(xx,yy);
      pixels[Math.floor(yy/32)*8+Math.floor(xx/32)] += (darkInk ? 1-level : level)/1024;
    }
    return pixels.map(v=>Math.round(v*16)/16);
  } finally { bitmap.close(); }
}

byId('file').addEventListener('change', async e => {
  const file=e.target.files[0];
  if(!file) return;
  const request=++revision;
  try {
    const pixels = await readPixels(file);
    if(request!==revision) return;
    uploaded={pixels,name:file.name};
    if(!select.querySelector('[value="upload"]')) select.add(new Option('Your image','upload'));
    select.value='upload'; byId('condition').value='clean'; display(uploaded);
    put('feedback', 'Opened ' + file.name + ' on this device.');
  } catch(error) {
    if(request===revision) put('feedback', error instanceof Error ? error.message : 'Image could not be read.');
  } finally { e.target.value=''; }
});
