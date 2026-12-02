const DraftOutput = (() => {
  const esc=v=>String(v).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&apos;'}[c]));
  const xy=p=>p.join(' ');
  function box(p) {
    const xx=p.map(v=>v[0]), yy=p.map(v=>v[1]);
    return [Math.min(...xx),Math.min(...yy),Math.max(...xx),Math.max(...yy)];
  }
  function mark(p,size=2){return '<path d="M '+(p[0]-size)+' '+p[1]+' h '+size*2+' M '+p[0]+' '+(p[1]-size)+' v '+size*2+'" stroke="currentColor" fill="none"/>';}
  function ruler(x,y) {
    let d='M '+x+' '+y+'h50';
    for(let i=0;i<=50;i+=5)d+=' M '+(x+i)+' '+y+'v-'+(i%10?2:4);
    return '<g stroke="#273f39" stroke-width=".4" fill="none"><path d="'+d+'"/></g><text x="'+x+'" y="'+(y+5)+'" font-family="sans-serif" font-size="3.4">0</text><text x="'+(x+50)+'" y="'+(y+5)+'" text-anchor="end" font-family="sans-serif" font-size="3.4">50 mm</text>';
  }
  function ink(r) {
    return '<path d="'+Dart.path(r.final)+'Z" fill="none" stroke="#173d35" stroke-width=".55"/><path d="M '+xy(r.t)+' L '+xy(r.tip)+' L '+xy(r.t2)+'" fill="none" stroke="#933a28" stroke-width=".5"/><path d="M '+xy(r.mid)+' L '+xy(r.o)+'" fill="none" stroke="#555" stroke-width=".35" stroke-dasharray="2 1.5"/><g color="#333" stroke-width=".4">'+mark(r.o)+'</g><circle cx="'+r.tip[0]+'" cy="'+r.tip[1]+'" r="1" stroke="#933a28" stroke-width=".35" fill="white"/>';
  }
  function svg(m,r) {
    const [l,t,right,b]=box(r.final.flat()),w=Math.max(140,right-l+20),h=b-t+49;
    return '<svg xmlns="http://www.w3.org/2000/svg" width="'+w+'mm" height="'+h+'mm" viewBox="0 0 '+w+' '+h+'"><title>'+esc(m.name)+'</title><desc>净样，无缝份。实际大小打印，检查 50 mm 标尺。直线省口桥接，裁布前请合省修顺。</desc><g transform="translate('+(10-l)+' '+(17-t)+')">'+ink(r)+'</g><g font-family="sans-serif" fill="#213a33"><text x="10" y="9" font-size="4.5">'+esc(m.name)+' · 净样 / 1:1</text><text x="10" y="'+(h-16)+'" font-size="3.5">省口直连 · 合省修顺边缘 · 无缝份 / NO SEAM ALLOWANCE</text></g>'+ruler(10,h-8)+'</svg>';
  }
  function pages(m,r) {
    const [l,t,ri,b]=box(r.final.flat()),w=184,h=250;
    const cols=Math.ceil((ri-l+6)/w),rows=Math.ceil((b-t+6)/h);
    let out='';
    for(let row=0;row<rows;row++)for(let col=0;col<cols;col++){
      const label=(row+1)+'-'+(col+1);
      out+='<div class="sheet"><svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 210 297"><g font-family="sans-serif" fill="#234038"><text x="13" y="10" font-size="4.2">'+esc(m.name)+' · '+label+' / '+rows+' 行 × '+cols+' 列</text><text x="13" y="16" font-size="3.1">净样 / 无缝份 · A4 100% · 沿框线平接相邻页，同排从左向右。</text></g><svg x="13" y="21" width="'+w+'" height="'+h+'" viewBox="'+[l-3+col*w,t-3+row*h,w,h].join(' ')+'">'+ink(r)+'</svg><rect x="13" y="21" width="'+w+'" height="'+h+'" fill="none" stroke="#777" stroke-width=".25" stroke-dasharray="2 1"/>'+ruler(13,282)+'<text x="198" y="284" font-size="3.4" text-anchor="end" font-family="sans-serif">省口直连 · 合省后修顺 / '+label+'</text></svg></div>';
    }
    return out;
  }
  return {esc,box,mark,ruler,svg,pages};
})();
