const slipDialog=document.getElementById('slip');
const bandActions=(selection)=>selection.map((leaf,b)=>({
  place:labels[b],store:leaves[leaf][0],number:'0'+(leaf+1),moved:leaf,
  phrase:leaves[leaf][b+1],
  motion:leaf===0?'保留第一叶':('向左翻过 '+leaf+' 张'),
}));
function openSlip(){
  const actions=bandActions(state);
  document.getElementById('slip-code').textContent=actions.map(row=>row.number).join(' · ');
  const list=document.getElementById('slip-list');
  list.replaceChildren(...actions.map(row=>{
    const li=document.createElement('li'),name=document.createElement('strong'),move=document.createElement('span');
    name.textContent=row.place+'　'+row.number+' '+row.store;move.textContent=row.motion;li.append(name,move);return li;
  }));
  slipDialog.showModal();
}
function svgNode(type,attrs,content){
  const element=document.createElementNS('http://www.w3.org/2000/svg',type);
  for(const [key,value] of Object.entries(attrs))element.setAttribute(key,value);
  if(content)element.textContent=content;return element;
}
function saveSlip(){
  const actions=bandActions(state),code=actions.map(row=>row.number).join(' · ');
  const card=svgNode('svg',{width:'148mm',height:'105mm',viewBox:'0 0 148 105'});
  card.append(svgNode('title',{},'打烊后，街还开着 · 纸本翻叶单 '+code));
  card.append(svgNode('rect',{width:148,height:105,fill:'#f9edd4'}));
  const label=(x,y,msg,size=3.6,color='#243b45')=>card.append(svgNode('text',{x,y,'font-family':'Noto Sans CJK SC,Microsoft YaHei,sans-serif','font-size':size,fill:color},msg));
  const rule=(x,y,x2)=>card.append(svgNode('line',{x1:x,y1:y,x2:x2,y2:y,stroke:'#837c66','stroke-width':.25}));
  label(8,11,'打烊后，街还开着',5.6);label(97,10,'纸本翻叶单  /  A6',3.2);rule(8,15,140);
  label(8,22,'组合 '+code,4.3);label(8,29,'封面向左打开。三道先全部回到第 01 叶，再分道翻。',3.5);
  actions.forEach((r,b)=>{
    const y=39+b*18;
    label(8,y,r.place+'　'+r.number+' '+r.store,4.2);label(77,y,r.motion,3.8,'#864d32');
    // Six printed squares reproduce the six bindings in the physical stack.
    for(let i=0;i<6;i++)card.append(svgNode('rect',{x:112+i*4.3,y:y-3,width:3,height:3,fill:i===r.moved?'#243b45':i<r.moved?'#93a598':'none',stroke:'#566e6b','stroke-width':.35}));
    label(8,y+7,r.phrase,3.6);rule(8,y+11,140);
  });
  label(8,96,'方格从左到右为 01–06：深色＝右页现在露出的叶，浅色＝已经翻过。',3.15);
  downloadSvg(new XMLSerializer().serializeToString(card),'夜街-纸本翻叶单-'+state.map(i=>i+1).join('')+'.svg');
  document.getElementById('slip-output').textContent='已生成 A6 翻叶单。';
}
document.getElementById('open-slip').onclick=openSlip;
document.getElementById('close-slip').onclick=()=>slipDialog.close();
document.getElementById('save-slip').onclick=saveSlip;
slipDialog.addEventListener('close',()=>{document.getElementById('slip-output').textContent='';});
