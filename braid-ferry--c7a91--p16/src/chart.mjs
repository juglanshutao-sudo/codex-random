const paint=['#69d4c0','#ffac77','#e7d588','#b4b8f3'];
export function topology(word){
  const order=[0,1,2,3];
  return word.map(g=>{
    const lo=Math.abs(g)-1, hi=lo+1, over=g>0?lo:hi;
    const segments=order.map((strand,from)=>({strand,from,to:from===lo?hi:from===hi?lo:from,over:from===over}));
    [order[lo],order[hi]]=[order[hi],order[lo]];return segments;
  });
}
export const notation=g=>'σ'+['','₁','₂','₃'][Math.abs(g)]+(g<0?'⁻¹':'');
export const wordText=w=>w.length?w.map(notation).join(' '):'identity';
export function chart(word,{mini=false,selected=-1,span=1,interactive=false}={}){
  const W=mini?280:700,H=mini?95:220,pad=mini?10:43,top=mini?15:39,row=mini?22:46;
  const n=word.length||1,cw=(W-2*pad)/n,y=i=>top+row*i,left=i=>pad+i*cw;
  const thick=mini?4:6.8, back=mini?'#253e40':'#123638';
  const segments=topology(word), ends=word.length?segments.at(-1).slice().sort((a,b)=>a.to-b.to).map(i=>i.strand):[0,1,2,3];
  let html='';
  if(!mini){
    for(let i=0;i<4;i++)html+='<line x1="25" y1="'+y(i)+'" x2="'+(W-25)+'" y2="'+y(i)+'" stroke="#78908a" opacity=".25" stroke-dasharray="2 5"/>';
    if(selected>=0&&span>0&&word.length)html+='<rect class="rewrite-span" data-start="'+selected+'" data-size="'+span+'" x="'+left(selected)+'" y="9" width="'+(Math.min(span,n-selected)*cw)+'" height="191" rx="7" fill="#82dbc1" fill-opacity=".08" stroke="#76b2a1" stroke-dasharray="3 5" stroke-opacity=".55"/>';
    if(selected>=0&&span===0)html+='<path class="gap-mark" data-gap="'+selected+'" d="M'+left(selected)+' 8v192" stroke="#f2c077" stroke-width="4" stroke-dasharray="5 5"/>';
    for(let i=0;i<=n;i++)html+='<path d="M'+left(i)+' 18v5 M'+left(i)+' 186v5" stroke="#6a8b84"/>';
  }
  const paths=(d,idx,over)=>{
    const color=mini?['#16716a','#af582f','#8a7024','#635e9b'][idx]:paint[idx];
    return (over?'<path d="'+d+'" fill="none" stroke="'+(mini?'#f8f4e7':back)+'" stroke-width="'+(thick+6)+'"/>':'')+'<path d="'+d+'" fill="none" stroke="'+color+'" stroke-width="'+thick+'"/>';
  };
  segments.forEach((ss,i)=>{
    const x=left(i),end=x+cw;
    for(const s of [...ss.filter(s=>!s.over),...ss.filter(s=>s.over)]){
      const d='M'+x+' '+y(s.from)+' C'+(x+cw*.45)+' '+y(s.from)+' '+(end-cw*.45)+' '+y(s.to)+' '+end+' '+y(s.to);
      html+=paths(d,s.strand,s.over);
    }
  });
  if(!word.length)for(let i=0;i<4;i++)html+=paths('M'+pad+' '+y(i)+' H'+(W-pad),i,false);
  if(!mini){
    for(let i=0;i<4;i++){
      html+='<g class="endpoint" font-family="monospace" font-size="12" fill="#c4d4c9" text-anchor="middle"><text x="16" y="'+(y(i)+4)+'">'+String.fromCharCode(65+i)+'</text><text x="'+(W-16)+'" y="'+(y(i)+4)+'">'+String.fromCharCode(65+ends[i])+'</text></g>';
      html+='<circle cx="'+pad+'" cy="'+y(i)+'" r="4.7" fill="'+paint[i]+'"/><circle cx="'+(W-pad)+'" cy="'+y(i)+'" r="4.7" fill="'+paint[ends[i]]+'"/>';
    }
    if(interactive)for(let i=0;i<word.length;i++)html+='<rect class="hit" data-slot="'+i+'" x="'+left(i)+'" y="8" width="'+cw+'" height="193" fill="transparent"><title>Crossing '+(i+1)+' · '+notation(word[i])+'</title></rect>';
  }
  return '<svg class="chart-svg" data-origin="'+pad+'" data-cell="'+cw+'" viewBox="0 0 '+W+' '+H+'" role="img" aria-label="Braid diagram, left to right: '+wordText(word)+'">'+html+'</svg>';
}
