'use strict';
module.exports=function eventSmoke(src,Rim,ArtTools){
 const nodes=new Map(),press=[];
 const create=()=>({dataset:{},attrs:{},svg:{},setAttribute(k,v){this.attrs[k]=v;},querySelector(s){if(s==='svg')return this.svg;throw Error(s);},setPointerCapture(){}});
 const groups={};for(const [field,ids] of Object.entries({mode:['model','projection','fold'],view:['A','B'],index:[0,1,2]})){
 groups['[data-'+field+']']=ids.map(x=>{const e=create();e.dataset[field]=String(x);return e;});
 }
 const document={querySelector(sel){if(!nodes.has(sel))nodes.set(sel,create());return nodes.get(sel);},querySelectorAll(sel){if(!groups[sel])throw Error(sel);return groups[sel];}};
 Function('document','Rim','ArtTools',src)(document,Rim,ArtTools);
 const $=document.querySelector;
 const check=(value,name)=>{if(!value)throw Error(name);press.push(name);};
 check($('#stage').innerHTML.includes('<polygon'),'mounted model');
 for(let i=0;i<3;i++){groups['[data-index]'][i].onclick();check($('#get-pdf').href.endsWith(Rim.scenes[i].id+'.pdf'),'selected '+Rim.scenes[i].id);}
 groups['[data-view]'][1].onclick();check($('#azimuth').value===180&&$('#scan-side').value==='B','B-side pose');
 groups['[data-mode]'][1].onclick();check($('#view-status').textContent.includes('实际投影'),'finite projection');
 $('#azimuth').oninput({target:{value:'177'}});check($('#azimuth').value===177,'projection angle input');
 groups['[data-mode]'][2].onclick();const flat=$('#stage').innerHTML;
 $('#fold').oninput({target:{value:100}});check(flat!==$('#stage').innerHTML&&!$('#fold-field').hidden,'hinged mesh');
 $('#reset').onclick();check($('#azimuth').value===32&&$('#el-value').value==='32°','reset');
 const stage=$('#stage');stage.onpointerdown({clientX:100,pointerId:3});stage.onpointermove({clientX:190,pointerId:3});stage.onpointerup();
 check($('#azimuth').value!==32,'drag');
 const chart=$('#chart').innerHTML;$('#scan-axis').onchange({target:{value:'elevation'}});check(chart!==$('#chart').innerHTML,'eye offset plot');
 return press;
};
