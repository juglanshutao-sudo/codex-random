/* Shared geometry for the rehearsal, cutting estimate and full-size punch guide. */
(function (root) {
  const defaults = {width:105, height:148, thickness:4, spine:10, end:14, side:'right'};
  const limits = {width:[45,190], height:[60,245], thickness:[1,18], spine:[5,30], end:[5,40]};
  const labels = {width:'书宽',height:'书高',thickness:'厚度',spine:'脊边距',end:'天地留边'};
  function validate(p) {
    for (const [key, [min,max]] of Object.entries(limits)) {
      if (!Number.isFinite(p[key]) || p[key]<min || p[key]>max)
        return labels[key]+'须在 '+min+'–'+max+' mm 之间。';
    }
    if ((p.height-2*p.end)/3<8) return '孔距不足 8 mm，请减小天地留边或增加书高。';
    if (!['left','right'].includes(p.side)) return '请选择左侧或右侧装订。';
    return '';
  }
  const recipes = [
    ['start',2,'从书芯起针','在书芯中层留出线尾，从第 2 孔出到正面。'],
    ['spine',2,'抱住书脊','从正面第 2 孔绕过书脊，在反面同孔入针，穿回正面。'],
    ['move',1,'向天头行针','沿正面由第 2 孔走向第 1 孔，穿到反面。'],
    ['spine',1,'绕过上端书脊','从反面第 1 孔绕过书脊，在正面同孔入针，穿回反面。'],
    ['head',1,'包住天头','由反面第 1 孔越过书的上边，在正面同孔入针，穿回反面。'],
    ['move',2,'沿反面折返','沿反面由第 1 孔走向第 2 孔，穿到正面。'],
    ['move',3,'越过中段','沿正面由第 2 孔走向第 3 孔，穿到反面。'],
    ['spine',3,'环抱第三孔','从反面第 3 孔绕过书脊，在正面同孔入针，穿回反面。'],
    ['move',4,'向地脚行针','沿反面由第 3 孔走向第 4 孔，穿到正面。'],
    ['spine',4,'绕过下端书脊','从正面第 4 孔绕过书脊，在反面同孔入针，穿回正面。'],
    ['tail',4,'包住地脚','由正面第 4 孔越过书的下边，在反面同孔入针，穿回正面。'],
    ['move',3,'返回第三孔','沿正面由第 4 孔走向第 3 孔，穿到反面。'],
    ['finish',2,'与线尾会合','沿反面走向第 2 孔，入针只穿到最初留线尾的书芯中层。'],
    ['tie',2,'在书芯收结','在第 2 孔的中层将针线与预留线尾打平结，修剪并藏入页间。']
  ];
  const opposite = face => face==='front'?'back':'front';
  function make(p) {
    const err=validate(p); if(err) throw new RangeError(err);
    const pitch=(p.height-2*p.end)/3;
    const hole=(n,face)=>({x:((p.side==='right')===(face!=='back'))?p.width-p.spine:p.spine,y:p.end+(n-1)*pitch});
    const coords=(n,feature)=>{
      const a=hole(n,'front');
      if(feature==='spine') a.x=p.side==='left'?0:p.width;
      if(feature==='head') a.y=0;
      if(feature==='tail') a.y=p.height;
      return a;
    };
    let face='core',number=2;
    let steps=recipes.map(([kind,target,title,detail])=>{
      const pieces=[];
      function line(from,to,plane,group) {
        pieces.push({from,to,plane,group,length:Math.hypot(from.x-to.x,from.y-to.y,from.z-to.z)});
      }
      const z={front:0,core:p.thickness/2,back:p.thickness};
      const point=(n,f,edge)=>({...coords(n,edge),z:z[f]});
      const startFace=face, startHole=number;
      const change=(dest,edge,group)=>{
        line(point(target,face,edge),point(target,dest,edge),edge||'bore',group); face=dest;
      };
      if(kind==='start') change('front',null,'bore');
      if(kind==='move'||kind==='finish'){
        line(point(number,face),point(target,face),face,'run');
        change(kind==='finish'?'core':opposite(face),null,'bore');
      }
      if(['spine','head','tail'].includes(kind)){
        line(point(target,face),point(target,face,kind),face,'wrap');
        change(opposite(face),kind,'edge');
        line(point(target,face,kind),point(target,face),face,'wrap');
        change(opposite(face),null,'bore');
      }
      number=target;
      return {kind,title,detail,startFace,startHole,face,hole:number,pieces,
        length:pieces.reduce((n,s)=>n+s.length,0)};
    });
    const totals={run:0,wrap:0,edge:0,bore:0};
    for(const step of steps) for(const s of step.pieces) totals[s.group]+=s.length;
    const length=Object.values(totals).reduce((a,b)=>a+b,0);
    return {hole,pitch,steps,totals,length,allowance:120,cut:Math.ceil((length+120)/10)};
  }
  const api={defaults,limits,validate,make};
  if(typeof module!=='undefined') module.exports=api;
  root.Bindery=api;
})(typeof globalThis!=='undefined'?globalThis:this);
