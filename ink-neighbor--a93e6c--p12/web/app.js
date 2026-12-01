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
function display(record) {
  const r = classify(record.pixels);
  paint(byId('query'), record.pixels);
  put('source', record.id === undefined ? 'Local image · ' + record.name : 'Held-out image #' + record.id);
  put('guess', r.guess);
  put('truth', record.truth === undefined ? 'Reference label unknown' : 'Reference label ' + record.truth);
  put('status', r.accepted ? 'Accepted' : 'Held for review');
  byId('status').classList.toggle('held', !r.accepted);
  put('confidence', pct(r.conf));
  put('distance', r.nearest.toFixed(3));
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
  const matches = r.ranked.filter(item=>item.label===r.guess).length;
  put('agreement', matches + ' of 5 nearest examples carry the model’s leading label. The linear classifier uses all 64 pixels.');
}

const select = byId('cases');
model.cases.forEach((entry, i) => select.add(new Option(entry.name, String(i))));
let uploaded, revision = 0;
select.addEventListener('change', () => {
  revision++;
  put('feedback', '');
  display(select.value === 'upload' ? uploaded : model.cases[Number(select.value)]);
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
    select.value='upload'; display(uploaded);
    put('feedback', 'Opened ' + file.name + ' on this device.');
  } catch(error) {
    if(request===revision) put('feedback', error instanceof Error ? error.message : 'Image could not be read.');
  } finally { e.target.value=''; }
});
