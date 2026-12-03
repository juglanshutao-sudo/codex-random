(function(host){
  const P=host.Parade;
  function sheet(key){
    const E=P.editions[key],width=(E.modules.length+1)*32,travel=32;
    const x=(297-width-travel)/2+travel,seam=91,span=E.modules.reduce((a,k)=>a+P.height[k],0)*.5;
    const hi=seam-span,lo=seam+span,ink="#173c3b",rust="#a13c2c",blue="#27596b";
    const text=(x,y,s,size,col=ink,anchor="start")=>'<text x="'+x+'" y="'+y+'" fill="'+col+'" text-anchor="'+anchor+'" font-size="'+size+'">'+s+'</text>';
    const line=(x1,y1,x2,y2,c,w=.35,id="")=>'<line id="'+id+'" x1="'+x1+'" y1="'+y1+'" x2="'+x2+'" y2="'+y2+'" stroke="'+c+'" stroke-width="'+w+'"/>';
    const tip=(cx,label,no)=>'<path id="stop-'+no+'" d="M'+cx+' '+hi+'l-2 -3h4z" fill="'+rust+'"/>'+text(cx,hi-5,label,3.3,rust,"middle");
    let out='<svg xmlns="http://www.w3.org/2000/svg" width="297mm" height="210mm" viewBox="0 0 297 210"><title>'+E.title+' · 平铺定位底板</title><g font-family="Arial,Noto Sans CJK SC,sans-serif">';
    out+=text(12,13,'少一把伞 / '+E.eng,6)+text(12,20,'平铺定位底板 · FLAT REGISTER',3.6,rust)+text(285,13,'A4  /  100%',3,ink,"end");
    out+='<rect id="runway" x="'+(x-travel)+'" y="'+hi+'" width="'+(width+travel)+'" height="'+span+'" fill="#fff9eb" stroke="#a6a99b" stroke-width=".3"/>';
    out+='<rect id="lower-bed" x="'+x+'" y="'+seam+'" width="'+width+'" height="'+span+'" fill="#edf0e3" stroke="'+blue+'" stroke-width=".4"/>';
    out+=line(x-travel-3,seam,x+width+3,seam,ink,.55,"join-edge")+tip(x,'I / 起点',1)+tip(x-travel,'II / 左移',2);
    out+=line(x-travel+4,hi-9,x-4,hi-9,rust,.5)+text(x-16,hi-11,'← 32 mm',3,rust,"middle");
    for(const dx of [5,width-15])out+='<rect x="'+(x+dx)+'" y="'+(lo-1)+'" width="10" height="3.4" fill="none" stroke="'+blue+'" stroke-width=".35" stroke-dasharray="1 1"/>';
    out+=text(x,lo+6,'L  下带左角在此固定',3.2,blue)+text(x+width,lo+6,'两虚线框为胶带位置',3,blue,"end");
    out+=line(12,148,285,148,ink,.23);
    out+=text(12,158,'1  放下带',4)+text(12,165,'把胶舌折到背面。下带靠齐蓝框，',3.1)+text(12,171,'在下边两个虚框位置贴低黏胶带。',3.1);
    out+=text(108,158,'2  对起点',4)+text(108,165,'上带下边沿接缝，让上带左上角',3.1)+text(108,171,'对准 I 的三角尖，再数一遍。',3.1);
    out+=text(202,158,'3  左移一孔',4)+text(202,165,'上带沿长线水平滑到 II，下带不动。',3.1)+text(202,171,'露出的末格保留空白，再数一次。',3.1);
    out+=line(12,191,62,191,ink,.65,"gauge-50")+line(12,188,12,193,ink,.4)+line(62,188,62,193,ink,.4);
    out+=text(12,198,'用直尺量 50 mm。与纸带同倍率打印。',3.1)+text(285,193,'Flat register · left edge I → II',3,ink,"end");
    return out+'</g></svg>';
  }
  host.FlatMat={sheet};
})(typeof module==="object" && module.exports?module.exports:globalThis);
