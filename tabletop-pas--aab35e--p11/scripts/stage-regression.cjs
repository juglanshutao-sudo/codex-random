'use strict';
function runStageChecks(files) {
  const ids=[...files['index.html'].matchAll(/\bid="([^"]+)"/g)].map(m=>m[1]);
  const nodes={},media={matches:true};
  let raf, now=0, passed=0;
  function make(){
    const classes=new Set();
    return {value:'',textContent:'',attributes:{},children:[],checked:false,classList:{
      toggle(name,on){if(on)classes.add(name);else classes.delete(name)},contains(name){return classes.has(name)}},
      setAttribute(k,v){this.attributes[k]=v},addEventListener(n,fn){this['on'+n]=fn},append(node){this.children.push(node)},click(){this.onclick?.()}
    };
  }
  for(const id of ids) nodes[id]=make();
  const document={getElementById:id=>nodes[id],createElement:make,addEventListener(){}};
  const app=new Function('document','window','performance','requestAnimationFrame','cancelAnimationFrame',files['score.js']+'\n'+files['sound.js']+'\n'+files['stage.js']);
  app(document,{matchMedia:()=>media},{now:()=>now},f=>(raf=f,1),()=>raf=null);
  function equal(actual,want,label){if(actual!==want)throw Error(label+'; got '+actual+'; expected '+want);passed++}
  function seek(beat){nodes.seek.value=beat;nodes.seek.oninput()}
  for(const motion of [true,false]){
    media.matches=motion;
    for(const [beat,hand] of [[11.125,'R'],[21.625,'L'],[41.125,'R'],[60.125,'L'],[76.125,'R'],[90.125,'L']]){
      seek(beat);equal(nodes.contact.textContent,hand==='L'?'甲留指':'乙留指','title at '+beat);
      for(const h of ['L','R'])equal(nodes['hand'+h].classList.contains('touched'),h===hand,'fingertip '+h+' at '+beat);
    }
    seek(95.875);equal(nodes.next.textContent,'四拍静止后收束','hold');
    seek(96);equal(nodes.next.textContent,'全曲结束','end');equal(nodes.step.disabled,true,'stop');
  }
  for(const [b,count,half,onset] of [[2,'3','前半','3'],[4.5,'5','后半','3'],[5.125,'6','前半','3'],[19.5,'4','后半','4 后半'],[21,'6','前半','6'],[21.625,'6','后半','6 后半'],[95.875,'16','后半','13'],[96,'16','收束','13']]){
    seek(b);equal(nodes.count.textContent,count,'live beat '+b);
    equal(nodes.half.textContent,half,'half '+b);equal(nodes.onset.textContent,onset,'printed onset '+b);
  }
  function advance(seconds){now+=seconds*1000;raf(now)}
  for(const [id,length,overlap,holder] of [['short',4,.5,'甲留指'],['long',5,2,'乙留指']]){
    nodes[id].click();equal(nodes.tempo.value,'study','lesson speed');
    equal(nodes.exitlesson.hidden,false,'active lesson');equal(nodes[id].attributes['aria-pressed'],'true','lesson button');
    advance(2*60/36+.01);equal(nodes.contact.textContent,'甲乙共握','learner overlap');
    equal(nodes.lessonhint.textContent.includes('共握 '+overlap+' 拍'),true,'overlap instruction');
    advance((length-2)*60/36+.02);equal(nodes.move.textContent,'接稳','bounded lesson end');
    equal(nodes.contact.textContent,holder,'learner holder');equal(nodes.play.textContent,'↺ 再练','replay excerpt');
    equal(nodes.exitlesson.hidden,false,'repeat available');nodes.play.click();equal(nodes[id].attributes['aria-pressed'],'true','replay active');
    nodes.exitlesson.click();equal(nodes.exitlesson.hidden,true,'exit lesson');
  }
  return {passed};
}
if(typeof require!=='undefined' && require.main===module){
  const fs=require('node:fs'), path=require('node:path');
  const files=Object.fromEntries(['index.html','score.js','sound.js','stage.js'].map(p=>[p,fs.readFileSync(path.join(__dirname,'..',p),'utf8')]));
  console.log(JSON.stringify(runStageChecks(files)));
}
