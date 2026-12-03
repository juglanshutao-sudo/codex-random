import {canonical,groupNames,judge,motif,numerals,serial} from './core.mjs';

const positions = value => Array.isArray(value) && value.length===5 && value.every(v=>Number.isInteger(v) && v>=0 && v<5);
export function recordRound(truth,guess){
  return {truth:[...truth],guess:[...guess],...judge(truth,guess)};
}
export function readRound(raw){
  if(!raw || !positions(raw.truth)) return null;
  if(positions(raw.guess)) return recordRound(raw.truth,raw.guess);
  if(Number.isInteger(raw.score) && raw.score>=0 && raw.score<=10) return {truth:[...raw.truth],score:raw.score};
  return null;
}
export const pairName=([i,j]) => (i+1)+'–'+(j+1);
const labels = list => list.map(i=>groupNames[i]).join(' ');
export function roundNotes(r){
  if(!r.guess)return ['原纹　'+labels(canonical(r.truth)), '旧藏仅记录原纹、分数'];
  return ['原纹　'+labels(canonical(r.truth)), '作答　'+labels(r.guess),
    r.errors.length?'错对　'+r.errors.map(pairName).join('、'):'十对全合'];
}
export function foldSvg(records){
  const columns=records.map((r,i)=>{
    const lines=roundNotes(r).slice(0,2);
    if(r.guess){
      if(!r.errors.length)lines.push('十对全合');
      else for(let j=0;j<r.errors.length;j+=4)lines.push((j===0?'错对　':'　　　')+r.errors.slice(j,j+4).map(pairName).join('、'));
    }
    const caption=lines.map((line,j)=>'<text x="0" y="'+(141+j*25)+'">'+line+'</text>').join('');
    return '<g transform="translate('+(30+i*242)+' 83)"><text>第'+numerals[i]+'札 · 纹 '+String(serial(r.truth)).padStart(2,'0')+'</text><svg x="0" y="13" width="133" height="83" '+motif(r.truth,'#234136').slice(5)+'<text y="111">'+r.score+' / 10 对</text>'+caption+'</g>';
  }).join('');
  const metadata=records.map(readRound);
  return '<svg xmlns="http://www.w3.org/2000/svg" width="750" height="362" viewBox="0 0 750 362"><title>五缕香札 · 三札折帖</title><metadata>'+JSON.stringify({format:'five-incenses/2',rounds:metadata})+'</metadata><rect width="750" height="362" fill="#f4f0e5"/><g fill="#234136" font-family="serif" font-size="15"><text x="30" y="43" font-size="26">五缕香札 · 三札折帖</text>'+columns+'</g></svg>';
}
