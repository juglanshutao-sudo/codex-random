/* Vector artwork for the edition. The preview and the download share these bytes. */
const Plate = (() => {
  const P = typeof module === 'undefined' ? Press : require('./engine.js');
  const {f,safe,R}=P, tau=Math.PI*2;
  const cells='ABCDEFGH';
  const roman=['I','II','III','IV','V','VI','VII'];
  const pos=(x,y)=>f(x)+' '+f(y);
  const path=(d,attrs='')=>'<path d="'+d+'" '+attrs+'/>';
  const line=(x1,y1,x2,y2,attrs='')=>path('M'+pos(x1,y1)+'L'+pos(x2,y2),attrs);
  const circle=(x,y,r,attrs='')=>'<circle cx="'+f(x)+'" cy="'+f(y)+'" r="'+f(r)+'" '+attrs+'/>';
  const text=(x,y,value,size,attrs='')=>'<text x="'+f(x)+'" y="'+f(y)+'" font-size="'+size+'" '+attrs+'>'+safe(String(value))+'</text>';
  const mono='font-family="monospace"', serif='font-family="Georgia,serif"';
  function contours(g,col){
    // Each family of isolines follows the same geometry that weights the star field.
    const out=[]; let columns=1;
    if(g.recipe.field==='split')columns=2;
    for(let k=0;k<columns;k++)for(let n=-25;n<=25;n++){
      const q=n/25, pts=[],steps= g.recipe.field==='halo'?200:120;
      for(let i=0;i<=steps;i++){
        const t=i/steps, a=t*tau, h=g.phase, b=g.warp;
        let u,v;
        if(g.recipe.field==='drift'){
          u=t*1.24-.12;
          v=.76-.53*u+.105*Math.sin(5.4*u+h);
          v+=q*(.112+.046*Math.sin(7*u+b))+.019*Math.sin(15*u+h+q*5)+.009*Math.cos(42*u+q*2+b);
        }else if(g.recipe.field==='halo'){
          const rad=.36+q*(.075+.018*Math.sin(4*a+h))+.018*Math.sin(3*a+h)+.013*Math.cos(7*a+b+q*2);
          u=.52+Math.cos(a)*rad/1.45;v=.50+Math.sin(a)*rad;
        }else{
          v=t*1.24-.12;
          u=k===0?.29+.09*Math.sin(4*v+h):.74+.07*Math.cos(6*v+h);
          u+=q*(.07+.029*Math.sin(6*v+b+k))+.017*Math.cos(13*v+h+q*3)+.006*Math.sin(42*v+b+q);
        }
        pts.push((i?'L':'M')+pos(R.x+R.w*u,R.y+R.h*v));
      }
      const opacity=f(.22+.24*(1-Math.abs(q))) ;
      out.push(path(pts.join('')+(g.recipe.field==='halo'?'Z':''),'stroke="'+(n%5===0?col.bright:col.mid)+'" stroke-width="'+(n%5===0?1.25:.85)+'" opacity="'+opacity+'"'));
    }
    return '<g fill="none" clip-path="url(#field-clip)">'+out.join('')+'</g>';
  }
  function graticule(col) {
    const out=[];
    for(let i=0;i<=8;i++){
      const x=R.x+i*R.w/8;
      out.push(line(x,R.y,x,R.y+R.h,'stroke-dasharray="2 7"'));
      if(i<8)out.push(text(x+R.w/16,R.y-10,cells[i],12,'text-anchor="middle" stroke="none" fill="'+col.mid+'"'));
    }
    for(let j=0;j<=4;j++){
      const y=R.y+j*R.h/4;
      out.push(line(R.x,y,R.x+R.w,y,'stroke-dasharray="2 7"'));
      if(j<4)out.push(text(R.x-11,y+R.h/8,'0'+(j+1),10,'text-anchor="end" stroke="none" fill="'+col.mid+'"'));
    }
    const poleX=R.x+R.w*.49,poleY=R.y+R.h*.5;
    [100,205,312,421].forEach(r=>out.push(circle(poleX,poleY,r,'clip-path="url(#field-clip)" fill="none" stroke-width=".72"')));
    for(let i=0;i<12;i++){
      const a=i*Math.PI/6;
      out.push(line(poleX+90*Math.cos(a),poleY+90*Math.sin(a),poleX+710*Math.cos(a),poleY+710*Math.sin(a),'clip-path="url(#field-clip)" stroke-width=".72"'));
    }
    return '<g '+mono+' stroke="'+col.mid+'" opacity=".65" stroke-width=".75">'+out.join('')+'</g>';
  }
  function symbols(g,col) {
    const lines=[],marks=[],labels=[];
    g.groups.forEach((group,index)=>{
      const points=group.ids.map(i=>g.stars[i]);
      lines.push(path(points.map((p,i)=>(i?'L':'M')+pos(p.x,p.y)).join(''),'stroke="'+col.bright+'" fill="none" stroke-width="1.7"'));
      points.forEach((p,i)=>{
        marks.push(circle(p.x,p.y,i?3.0:4.4,'fill="'+(i?col.star:col.bright)+'"'));
        if(!i) {
          marks.push(circle(p.x,p.y,8.7,'fill="none" stroke="'+col.bright+'" stroke-width=".85"'));
          marks.push(line(p.x-12,p.y,p.x+12,p.y,'stroke="'+col.bright+'" stroke-width=".85"'));
          marks.push(line(p.x,p.y-12,p.x,p.y+12,'stroke="'+col.bright+'" stroke-width=".85"'));
        }
      });
      const p=points.reduce((a,b)=>a.y>b.y?a:b);
      labels.push(text(p.x,p.y+20,roman[index]+' · '+group.name,17,
        serif+' font-style="italic" fill="'+col.star+'" stroke="'+col.bg+'" stroke-width="4" paint-order="stroke"'));
    });
    return '<g>'+lines.join('')+marks.join('')+labels.join('')+'</g>';
  }
  function compass(x,y,col){
    let out=circle(x,y,15,'fill="none" stroke="'+col.mid+'"');
    for(let i=0;i<8;i++){
      const a=i*Math.PI/4,outer=i%2?12:25, dx=Math.cos(a),dy=Math.sin(a);
      out+=path('M'+pos(x+dx*outer,y+dy*outer)+'L'+pos(x+dy*3,y-dx*3)+'L'+pos(x-dy*3,y+dx*3)+'Z',
        'fill="'+(i%2?col.mid:col.bright)+'"');
    }
    return out;
  }
  function render(g) {
    const r=g.recipe,c=P.INKS[r.ink], serial=(g.id>>>0).toString(16).slice(-4).toUpperCase();
    const base='fill="'+c.star+'"',dim='fill="'+c.mid+'"',accent='fill="'+c.bright+'"';
    return '<svg xmlns="http://www.w3.org/2000/svg" width="600mm" height="400mm" viewBox="0 0 1200 800" role="img" aria-label="'+safe(g.title)+' fictional star chart">'+
      '<title>'+safe(g.title)+' — Nocturne Press</title><desc>A fictional '+r.field+' field with '+g.stars.length+' stars and '+g.groups.length+' connected constellations.</desc>'+
      '<metadata id="recipe">'+safe(JSON.stringify(r))+'</metadata><defs><clipPath id="field-clip"><rect x="36" y="109" width="1128" height="571"/></clipPath></defs>'+
      '<rect width="1200" height="800" fill="'+c.bg+'"/>'+
      '<g '+mono+'>'+compass(57,48,c)+text(103,49,'NOCTURNE PRESS',18,accent+' letter-spacing="3"')+
      text(103,68,'INVENTED CELESTIAL SURVEY',10,dim+' letter-spacing="2.1"')+
      text(1163,48,'CHART  /  '+serial,18,accent+' text-anchor="end"')+text(1163,69,r.field.toUpperCase()+' SERIES',11,dim+' text-anchor="end" letter-spacing="1.8"')+'</g>'+
      graticule(c)+contours(g,c)+
      '<g id="stars" fill="'+c.star+'">'+g.stars.map(p=>circle(p.x,p.y,p.r,'opacity="'+p.light+'"')).join('')+'</g>'+
      symbols(g,c)+'<rect x="36" y="109" width="1128" height="571" fill="none" stroke="'+c.mid+'" stroke-width=".85"/>'+
      text(37,745,g.title,47,serif+' '+base)+text(39,772,'A FICTIONAL STAR ATLAS',12,mono+' '+accent+' letter-spacing="2.5"')+
      text(1163,741,g.stars.length+' stars  /  '+g.groups.length+' figures',18,'text-anchor="end" '+serif+' font-style="italic" '+base)+
      text(1163,772,'PLATE '+serial+'   ×   '+r.ink.toUpperCase(),12,mono+' text-anchor="end" '+dim+' letter-spacing="1.7"')+'</svg>';
  }
  return {render,roman,cells};
})();
if(typeof module!=='undefined')module.exports=Plate;
