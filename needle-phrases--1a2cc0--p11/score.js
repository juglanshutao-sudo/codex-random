(function(root) {
  "use strict";
  const dsp=typeof module!=="undefined" && module.exports ? require("./dsp.js") : root.Needle;
  const esc=s=>String(s).replaceAll("&","&amp;").replaceAll("<","&lt;").replaceAll(">","&gt;").replaceAll('"',"&quot;");
  function geometry(width) {
    const left=44,right=width-18,top=27,bottom=183;
    return {left,right,top,bottom,x:k=>left+(right-left)*k/8,y:p=>bottom-(bottom-top)*p/100};
  }
  function drawing(score,width=800,selected=-1,print=false) {
    const {left,right,top,bottom,x,y}=geometry(width);
    const line=(x1,y1,x2,y2,stroke,sw=1,more="")=>'<line x1="'+x1+'" y1="'+y1+'" x2="'+x2+'" y2="'+y2+'" stroke="'+stroke+'" stroke-width="'+sw+'" '+more+'/>';
    const txt=(x,y,t,color,size=11,anchor='start')=>'<text x="'+x+'" y="'+y+'" fill="'+color+'" font-size="'+size+'" text-anchor="'+anchor+'">'+esc(t)+'</text>';
    const pale='#c9c8af', grid='#45463f', accent='#ff754e', lime='#dafa80', black='#252722';
    const offset=print?42:0, height=260+offset;
    let str='<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 '+width+' '+height+'" width="'+width+'" height="'+height+'" role="img" aria-label="Read head path and fader, four beats" style="font-family:monospace"><rect width="100%" height="100%" fill="'+black+'"/>';
    if(print) str+=txt(left,24,score.name+'   /   '+score.bpm+' BPM',pale,16);
    str+='<g transform="translate(0,'+offset+')">';
    for(let p=0;p<=100;p+=25) {
      str+=line(left,y(p),right,y(p),grid)+txt(left-7,y(p)+3,p+'%',pale,10,'end');
    }
    for(let k=0;k<=8;k++){
      str+=line(x(k),top,x(k),bottom,grid,k%2?1:1.5,k%2?'stroke-dasharray="2,5"':'');
      if(k%2===0) str+=txt(x(k),15,k===8?'END':'0'+(k/2+1),pale,10,k===8?'end':'middle');
    }
    const timing=dsp.times(score), pointX=k=>x(timing[k]/2);
    const points=score.positions.map((p,k)=>pointX(k)+','+y(p)).join(' ');
    str+='<polygon points="'+left+','+bottom+' '+points+' '+right+','+bottom+'" fill="'+accent+'" opacity=".075"/>';
    str+='<polyline points="'+points+'" fill="none" stroke="'+accent+'" stroke-width="3" stroke-linejoin="round"/>';
    score.positions.forEach((p,k)=>{
      if(k===selected) str+='<circle cx="'+pointX(k)+'" cy="'+y(p)+'" r="10" fill="none" stroke="'+pale+'" stroke-width="1.5"/>';
      str+='<circle cx="'+pointX(k)+'" cy="'+y(p)+'" r="4.3" fill="'+(k===selected?pale:accent)+'" stroke="'+black+'" stroke-width="1.4"/>';
    });
    str+=txt(left,207,'FADER',pale,10);
    [...score.gates].forEach((g,k)=>{
      const w=(right-left)/16;
      str+='<rect x="'+(left+k*w+1)+'" y="215" width="'+Math.max(2,w-2)+'" height="15" rx="1" fill="'+(g==='1'?lime:grid)+'"/>';
    });
    for(let k=0;k<4;k++) str+=txt(x(k*2),247,'BEAT '+(k+1),pale,10);
    return str+'<line id="cursor" x1="'+left+'" x2="'+left+'" y1="'+top+'" y2="232" stroke="#fff9e8" stroke-width="2" opacity="0"/></g></svg>';
  }
  // One Hann-windowed FFT per block. Non-overlapping 256-frame windows cover each beat.
  function beatTable(score,pcm,rate) {
    const n=256, window=Array.from({length:n},(_,i)=>.5-.5*Math.cos(2*Math.PI*i/(n-1)));
    const sumsquares=window.reduce((s,w)=>s+w*w,0);
    const header='beat,source_start_pct,source_end_pct,fader_open_steps,rms,peak,band_0_500_rms,band_500_2000_rms,band_2000_nyquist_rms';
    const rows=[header];
    for(let beat=0;beat<4;beat++) {
      const start=Math.ceil(beat*pcm.length/4),end=Math.ceil((beat+1)*pcm.length/4);
      let energy=0,peak=0,blocks=0;
      const bands=[0,0,0];
      for(let i=start;i<end;i++){energy+=pcm[i]**2;peak=Math.max(peak,Math.abs(pcm[i]));}
      for(let i=start;i<end;i+=n) {
        const re=new Float64Array(n),im=new Float64Array(n);
        for(let k=0;k<n;k++) re[k]=(i+k<end?pcm[i+k]:0)*window[k];
        for(let a=1,b=0;a<n;a++){
          let m=n>>1;
          for(;b&m;m>>=1)b^=m;
          b^=m;
          if(a<b)[re[a],re[b]]=[re[b],re[a]];
        }
        for(let size=2;size<=n;size*=2){
          for(let j=0;j<size/2;j++){
            const c=Math.cos(-2*Math.PI*j/size),s=Math.sin(-2*Math.PI*j/size);
            for(let a=j;a<n;a+=size){
              const b=a+size/2, r=re[b]*c-im[b]*s, v=re[b]*s+im[b]*c;
              re[b]=re[a]-r;im[b]=im[a]-v;re[a]+=r;im[a]+=v;
            }
          }
        }
        for(let k=0;k<=n/2;k++){
          const hz=k*rate/n,band=hz<500?0:hz<2000?1:2;
          bands[band]+=(re[k]**2+im[k]**2)*(k===0||k===n/2?1:2)/(n*sumsquares);
        }
        blocks++;
      }
      const result=[beat+1,dsp.positionAt(score,beat*4),dsp.positionAt(score,(beat+1)*4),[...score.gates.slice(beat*4,beat*4+4)].filter(g=>g==="1").length];
      rows.push(result.concat([Math.sqrt(energy/(end-start)),peak,...bands.map(v=>Math.sqrt(v/blocks))].map(v=>v.toFixed(6))).join(','));
    }
    return rows.join('\n')+'\n';
  }
  const api={drawing,geometry,beatTable};
  if(typeof module!=="undefined" && module.exports) module.exports=api;else root.Notation=api;
})(globalThis);
