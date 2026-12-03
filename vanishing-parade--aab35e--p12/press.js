(function(host){
  const P=host.Parade;
  function sheet(key,mode="complete"){
    const E=P.editions[key],n=E.modules.length+1,w=n*P.pitch*.5;
    const span=E.modules.reduce((a,k)=>a+P.height[k],0)*.5, x=(297-w-8)/2, u=69,l=83;
    const ink="#173c3b",rust="#a13c2c",gold="#e0a345";
    const text=(x,y,s,size=3,col=ink,more="")=>'<text x="'+x+'" y="'+y+'" font-size="'+size+'" fill="'+col+'" '+more+'>'+s+'</text>';
    const line=(x1,y1,x2,y2,color=ink,width=.35,style="")=>'<line x1="'+x1+'" y1="'+y1+'" x2="'+x2+'" y2="'+y2+'" stroke="'+color+'" stroke-width="'+width+'" '+style+'/>';
    const rect=(x,y,w,h,style)=>'<rect x="'+x+'" y="'+y+'" width="'+w+'" height="'+h+'" '+style+'/>';
    const circ=(cx,cy,r,style)=>'<circle cx="'+cx+'" cy="'+cy+'" r="'+r+'" '+style+'/>';
    let out='<svg xmlns="http://www.w3.org/2000/svg" width="297mm" height="210mm" viewBox="0 0 297 210"><title>'+E.title+' '+mode+' · A4 100%</title><g font-family="Arial,Noto Sans CJK SC,sans-serif">';
    out+=text(12,12,'少一把伞 / '+E.eng,6)+text(12,19,({'complete':'演出版 • COMPLETE','blank':'补骨版 • MISSING RIB','proof':'透明校样 • TRACE'})[mode],3.5,rust);
    out+=text(285,14,'A4 LANDSCAPE  /  100%',3,ink,'text-anchor="end"');
    for(const [side,seam] of [["U",u],["L",l]]){
      const y=side==="U"?seam-span:seam;
      const color=side==="U"?rust:"#235b70";
      out+=rect(x,y,w,span,'fill="'+(mode==="proof"?"none":"#fff9eb")+'" stroke="'+ink+'" stroke-width=".3"');
      out+=rect(x+w,y,8,span,'fill="none" stroke="'+ink+'" stroke-width=".3" stroke-dasharray=".7 .7"');
      out+=text(x+w+3,y+span*.53,'胶',2.9)+text(x-2,y+span*.56,side,4,color,'text-anchor="end"');
      const marks=P.strip(key,side,mode==="blank"?null:E.target);
      out+='<g transform="translate('+x+' '+seam+') scale(.5)">'+marks.map(s=>P.mark(mode==="proof"?{...s,color}:s)).join("")+'</g>';
      if(mode==="blank" && side==="L"){
        // Four neutral candidates plus the shared eye. No chosen rib is printed.
        const cx=x+48;
        out+='<g data-guide="blank-B">';
        for(const endpoint of [-8,-4,4,8]){
          const px=cx+endpoint*.5;
          out+=line(px,seam+.16,px,seam+.76,"#fff9eb",.45);
          out+=line(px,seam+.16,px,seam+.76,ink,.16);
        }
        out+='<path data-guide="eye" d="M'+cx+' '+(seam+1.44)+'l.56 .56-.56 .56-.56-.56z" fill="#fff9eb" stroke="'+ink+'" stroke-width=".17"/></g>';
      }
      for(let j=0;j<n;j++){
        const hole=x+j*32+1.9,hy=seam+(side==="U"?-1.9:1.9);
        out+=circ(hole,hy,.8,'fill="none" stroke="'+ink+'" stroke-width=".25"');
        if(mode==="proof")out+=text(hole+1.4,hy+.7,side+P.labels[j],2.1,color);
        if((j===0 || side==="U"&&j===1)&&mode!=="proof"){
          out+=text(hole+1.5,hy+.7,side==="L"?"0":j===0?"I":"II",2.2,color);
        }
      }
    }
    out+=line(12,133,285,133,ink,.23);
    out+=text(12,141,'01  裁切 / CUT',4)+text(12,148,'沿两带的外边线裁下，保留虚线胶舌。',3.1)+text(12,154,'Cut two strips with their end tabs.',2.8);
    out+=text(12,161,'02  对孔 / REGISTER',4)+text(12,168,'上下带接缝相贴，分别粘成等周长纸环。',3.1)+text(12,174,'Join each tab under its left end. Stack rings.',2.8);
    out+=text(12,181,'03  移位 / SHIFT',4)+text(12,188,'先对 I 与 0，数一周。上带左移一格至 II 对 0。',3.1)+text(12,194,'Align I / 0, then II / 0. Count one full turn.',2.8);
    out+=text(109,141,'下带 B 的补骨 / MISSING RIB',4,rust)+text(109,148,'在留白版下带 B 找四短刻与菱形眼。',3.1);
    out+=text(109,154,'Choose one left tip and one right tip; join the eye.',2.75);
    const ox=138,oy=166;
    out+=line(ox-16,oy,ox+16,oy,ink,.3);
    for(const v of [-8,-4,4,8]){
      const vx=ox+v*1.5;out+=circ(vx,oy,.65,'fill="'+rust+'"')+text(vx,oy-2,String(v),2.8,ink,'text-anchor="middle"');
    }
    out+=circ(ox,oy+6,.9,'fill="none" stroke="'+ink+'" stroke-width=".4"');
    out+=text(109,180,'图为纸本的 3 倍。1 格 = 0.5 mm。',3.1)+text(109,186,'Read gold tips at both stops on the BLANK strips.',2.8);
    out+=text(109,192,'留白版先对 I，再对 II，各记一处线尾。',3.1);
    out+=text(212,141,'校准 / GAUGE',4)+text(212,149,'实线应为 50 mm。',3.1)+line(212,157,262,157,ink,.65);
    for(let i=0;i<=10;i++)out+=line(212+i*5,154.5+(i%2),212+i*5,158,ink,.35);
    out+=text(212,164,'周长 '+w+' mm · 孔距 32 mm',3)+text(212,171,'上层 U · 下层 L · 1:1',3);
    out+=text(212,181,'纸带从左向右读一周。',3.1)+text(212,188,'透明校样用于核对两带笔画来源。',3.1);
    return out+'</g></svg>';
  }
  host.Press={sheet};
})(typeof module==="object" && module.exports?module.exports:globalThis);
