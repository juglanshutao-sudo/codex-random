export const files = ['CIE_xyz_1931_2deg.csv', 'CIE_std_illum_D65.csv', 'CIE_std_illum_A_1nm.csv'];
export const defaults = {reference:'D65', target:48, mix:0, variant:1, adapted:true};
export const gridName = 'CIE-1931-2deg/360-830nm/1nm:v1';
const sum = a => a.reduce((s,x) => s+x, 0);
const dot = (a,b) => a.reduce((s,x,i) => s+x*b[i], 0);
const multiply = (m,v) => m.map(r => dot(r,v));
export const deltaE = (a,b) => Math.hypot(...a.map((v,i) => v-b[i]));

export function readData(texts) {
  const tables = texts.map(t => new Map(t.trim().split(/\r?\n/).map(line => {
    const [w,...v] = line.split(',').map(Number);
    return [w,v];
  })));
  const rows=[];
  for(let w=360; w<=830; w++) {
    const row=[w, ...(tables[0].get(w)??[]), ...(tables[1].get(w)??[]), ...(tables[2].get(w)??[])];
    if (row.length!==6 || !row.every(Number.isFinite)) throw Error('CIE 数据缺失或格式损坏');
    rows.push(row);
  }
  return rows;
}

// A single normalization constant gives the perfect diffuser Y=100.
export function lamp(rows, percentA) {
  const t=percentA/100;
  const spd=rows.map(r=>(1-t)*r[4]+t*r[5]);
  const k=100/sum(spd.map((s,i)=>s*rows[i][2]));
  const matrix=[1,2,3].map(c=>rows.map((r,i)=>r[c]*spd[i]*k));
  return {spd, matrix, white:matrix.map(sum)};
}
export const xyz=(lamp,r)=>multiply(lamp.matrix,r);
export function lab(v,white) {
  const epsilon=216/24389, kappa=24389/27;
  const [x,y,z]=v.map((c,i)=>{const t=c/white[i];return t>epsilon?Math.cbrt(t):(kappa*t+16)/116;});
  return [116*y-16,500*(x-y),200*(y-z)];
}
export function inspect(pair,light,adapted) {
  const samples=pair.map(r=>{
    const tristimulus=xyz(light,r);
    return {xyz:tristimulus,lab:lab(tristimulus,light.white),...display(tristimulus,light.white,adapted)};
  });
  return {samples,delta:deltaE(samples[0].lab,samples[1].lab)};
}

// Gram–Schmidt removes each reference-illuminant row from a trial direction.
function removeSpan(v,basis) {
  let residual=v.slice();
  for (const q of basis) {
    const coefficient=dot(residual,q);
    residual=residual.map((value,i)=>value-coefficient*q[i]);
  }
  return residual;
}
function generator(seed) {
  let state=seed>>>0;
  return ()=>{state=(Math.imul(1664525,state)+1013904223)>>>0;return state/4294967296;};
}
export function makePair(rows, reference, target, variant) {
  const center=target/100, amplitude=Math.min(center,1-center);
  if(amplitude===0) return [rows.map(()=>center),rows.map(()=>center)];
  const base=lamp(rows,reference==='D65'?0:100);
  const test=lamp(rows,reference==='D65'?100:0);
  const basis=[];
  for(const row of base.matrix) {
    const u=removeSpan(row,basis), n=Math.sqrt(dot(u,u));
    basis.push(u.map(x=>x/n));
  }
  const random=generator(variant);
  let bestDelta=-1, best;
  for(let candidate=0;candidate<24;candidate++) {
    const bumps=Array.from({length:8},()=>[395+random()*345,17+random()*57,2*random()-1]);
    const wave=rows.map(([w])=>sum(bumps.map(([c,s,a])=>a*Math.exp(-0.5*((w-c)/s)**2))));
    const residual=removeSpan(wave,basis);
    const maximum=Math.max(...residual.map(Math.abs));
    const direction=residual.map(x=>amplitude*(x/maximum));
    const pair=[1,-1].map(sign=>direction.map(v=>Math.min(1,Math.max(0,center+sign*v))));
    const score=deltaE(...pair.map(r=>lab(xyz(test,r),test.white)));
    if(score>bestDelta) {bestDelta=score;best=pair;}
  }
  return best;
}
const bradford=[[.8951,.2664,-.1614],[-.7502,1.7135,.0367],[.0389,-.0685,1.0296]];
const inverseBradford=[[.9869929,-.1470543,.1599627],[.4323053,.5183603,.0492912],[-.0085287,.0400428,.9684867]];
const d65=[.95047,1,1.08883];
const rgbMatrix=[[3.2404542,-1.5371385,-.4985314],[-.969266,1.8760108,.041556],[.0556434,-.2040259,1.0572252]];
export function display(values,white,adapted) {
  let viewpoint=values.map(x=>x/100);
  if(adapted) {
    const source=multiply(bradford,white.map(x=>x/100)), destination=multiply(bradford,d65);
    viewpoint=multiply(inverseBradford,multiply(bradford,viewpoint).map((v,i)=>v*destination[i]/source[i]));
  }
  const linear=multiply(rgbMatrix,viewpoint);
  const clipped=linear.some(v=>v< -1e-6 || v>1+1e-6);
  const channels=linear.map(v=>{const c=Math.max(0,Math.min(v,1));return Math.round(255*(c<=.0031308?12.92*c:1.055*c**(1/2.4)-.055));});
  return {hex:'#'+channels.map(v=>v.toString(16).padStart(2,'0')).join(''),clipped,linear};
}
export function validateState(s) {
  if(!s || !['D65','A'].includes(s.reference) || typeof s.adapted!=='boolean') throw Error('实验设置无效');
  for(const [key,lo,hi] of [['target',0,100],['mix',0,100],['variant',1,999999]]) {
    if(!Number.isInteger(s[key]) || s[key]<lo || s[key]>hi) throw Error('实验参数超出范围');
  }
  return Object.fromEntries(Object.keys(defaults).map(k=>[k,s[k]]));
}
export function unpack(value,rows) {
  if(value?.format!=='metamer-lamp/1' || value.grid!==gridName) throw Error('请选择本灯箱保存的 v1 实验文件');
  const state=validateState(value.settings), pair=value.reflectance;
  if(!Array.isArray(pair) || pair.length!==2 || pair.some(r=>!Array.isArray(r)||r.length!==rows.length||r.some(v=>typeof v!=='number'||!Number.isFinite(v)||v<0||v>1))) throw Error('反射率表必须包含两条有界的 471 点光谱');
  const base=lamp(rows,state.reference==='D65'?0:100);
  if(pair.some(r=>xyz(base,r).some((v,i)=>Math.abs(v-base.white[i]*state.target/100)>1e-6))) throw Error('文件中的反射率与匹配目标不符');
  return {state,pair};
}
export function pack(settings,reflectance) {
  return {format:'metamer-lamp/1',grid:gridName,settings:{...settings},reflectance};
}
// Signed per-nanometre contributions to each sample-1 minus sample-2 XYZ difference.
export function contributionTerms(pair, light) {
  return light.matrix.map(axis=>axis.map((weight,i)=>weight*(pair[0][i]-pair[1][i])));
}
export const bands=[[360,449],[450,499],[500,559],[560,619],[620,699],[700,830]];
export function contributionBands(reference,view,axis) {
  return bands.map(([start,end])=>{
    const sumRange = terms=>sum(terms[axis].slice(start-360,end-359));
    const base=sumRange(reference), current=sumRange(view);
    return {start,end,base,current,shift:current-base};
  });
}
export function csv(rows,pair,settings) {
  const light=lamp(rows,settings.mix);
  const base=contributionTerms(pair,lamp(rows,settings.reference==='D65'?0:100));
  const view=contributionTerms(pair,light);
  const keys=['wavelength_nm','R_1','R_2','x_bar','y_bar','z_bar','SPD_D65','SPD_A','SPD_view','percent_A','reference','target_percent','dX_ref','dY_ref','dZ_ref','dX_view','dY_view','dZ_view','source_license'];
  const attribution='International Commission on Illumination (CIE) | 10.25039/CIE.DS.xvudnb9b (2019) | 10.25039/CIE.DS.hjfjmt59 (2019) | 10.25039/CIE.DS.8jsxjrsn (2018) | joined 360-830 nm grid with modeled spectra | CC BY-SA 4.0 https://creativecommons.org/licenses/by-sa/4.0/';
  const lines=rows.map(([w,x,y,z,D,A],i)=>[w,pair[0][i],pair[1][i],x,y,z,D,A,light.spd[i],settings.mix,settings.reference,settings.target,...base.map(axis=>axis[i]),...view.map(axis=>axis[i]),i===0?attribution:''].join(','));
  return [keys.join(','),...lines].join('\r\n')+'\r\n';
}
