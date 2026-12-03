/* Source coordinates are fixed on the unfolded sheet. Creasing changes only the receiver. */
(function(root){
 const P=typeof module==='object'?require('./press.js'):root.Press;
 const integer=(v,a,b)=>Number.isInteger(v)&&v>=a&&v<=b;
 const inRange=(v,a,b)=>Number.isFinite(v)&&v>=a&&v<=b;
 const oldDrop=d=>Array.isArray(d)&&d.length===2&&inRange(d[0],0,.88)&&inRange(d[1],.13,.87);
 const paperDrop=d=>Array.isArray(d)&&d.length===2&&inRange(d[0],0,1)&&inRange(d[1],0,1);
 function decode(s){
   if(!s||![1,2].includes(s.version)||!integer(s.pressure,0,100)||!integer(s.angle,-12,12)||!integer(s.seed,1,100000)||!['open','closed','shown'].includes(s.phase)||!Array.isArray(s.dots)||s.dots.length>3||(s.phase!=='open'&&s.dots.length!==3))return null;
   if(!s.dots.every(s.version===1?oldDrop:paperDrop))return null;
   let legacy=s.legacy,dots=s.dots;
   if(s.version===1){
     legacy={dots:s.dots,angle:s.angle};
     dots=s.dots.map(d=>{const [x,y]=P.toSheet(-d[0]*300,(d[1]-.5)*400,s.angle,600,400);return [x/600,y/400];});
   }
   if(legacy&&(!integer(legacy.angle,-12,12)||!Array.isArray(legacy.dots)||legacy.dots.length>dots.length||!legacy.dots.every(oldDrop)))return null;
   for(const [k,n] of [['title',16],['note',72]])if(s[k]!==undefined&&(typeof s[k]!=='string'||s[k].length>n))return null;
   const card={version:2,pressure:s.pressure,angle:s.angle,seed:s.seed,phase:s.phase,dots,title:s.title||'',note:s.note||''};
   if(legacy)card.legacy={angle:legacy.angle,dots:legacy.dots.map(d=>[...d])};
   return card;
 }
 function wetField(card,w,h){
   const wet=new Uint16Array(w*h),old=card.legacy,seed=card.seed;
   if(old&&old.dots.length){
     const a=P.render(old.dots,0,seed,w,h);
     for(let y=0;y<h;y++)for(let x=0;x<w;x++){
       const [u,v]=P.fromSheet(x+.5,y+.5,old.angle,w,h),sx=Math.floor(u+w/2),sy=Math.floor(v+h/2);
       if(sx>=0&&sx<w&&sy>=0&&sy<h)wet[y*w+x]=a[sy*w+sx];
     }
   }
   for(let k=old?.dots.length||0;k<card.dots.length;k++){
     const [cx,cy]=card.dots[k],s=seed+k*71;
     for(let y=Math.max(0,Math.floor((cy-.28)*h));y<Math.min(h,(cy+.28)*h);y++)for(let x=Math.max(0,Math.floor((cx-.22)*w));x<Math.min(w,(cx+.22)*w);x++){
       const u=(x+.5)/w,v=(y+.5)/h,dx=(u-cx)/.116,dy=(v-cy)/.145,a=Math.atan2(dy,dx),r=Math.hypot(dx,dy);
       const broad=P.noise(u*13,v*16,s),grain=P.noise(u*113,v*144,s+7),fibres=P.noise(u*91+v*43,v*16,s+3);
       const boundary=.93+.24*Math.cos(3*a+s)+.17*Math.sin(5*a+s*.47)+.62*(broad-.5)+.18*(grain-.5);
       const edge=boundary-r,coverage=Math.max(0,Math.min(1,edge*15+.12)),ridge=Math.exp(-Math.abs(edge-.10)*20);
       const broken=P.noise(u*28,v*35,s+12),tongue=Math.abs(Math.sin(25*r+8*broad+3*broken+1.6*fibres));
       const amount=coverage*(.24+.53*broad+.16*grain+.24*ridge)*(1-(.18+.56*broken)*Math.exp(-tongue*tongue/.06));
       const i=y*w+x;wet[i]=Math.min(4095,wet[i]+Math.round(4095*Math.max(0,amount)));
     }
   }
   return wet;
 }
 function reflect(x,y,degrees,w,h){
   const a=degrees*Math.PI/180,c=Math.cos(a),s=Math.sin(a),u=(x-w/2)*c+(y-h/2)*s;
   return [x-2*c*u,y-2*s*u];
 }
 function press(wet,w,h,angle,pressure,seed){
   const field=Uint32Array.from(wet),received=new Uint32Array(wet.length);
   if(!pressure)return {field,received};
   for(let i=0;i<wet.length;i++)if(wet[i]){
     const x=i%w,y=Math.floor(i/w),[mx,my]=reflect(x+.5,y+.5,angle,w,h),xx=Math.floor(mx),yy=Math.floor(my);
     if(xx<0||xx>=w||yy<0||yy>=h)continue;
     const j=yy*w+xx;if(i===j)continue;
     const u=(xx+.5)/w,v=(yy+.5)/h;
     const tooth=.35*P.noise(u*21,v*25,seed+2)+.32*P.noise(u*66,v*105,seed+4)+.19*P.noise(u*153+v*85,v*15,seed+9)+.14*P.hash(xx,yy,seed);
     const taken=P.pair(wet[i],pressure,tooth)[1];
     // Share a reflected pixel footprint among its four neighbours. Rounded cumulative
     // weights preserve its integer budget without leaving a rotated checkerboard.
     const x0=Math.floor(mx-.5),y0=Math.floor(my-.5),fx=mx-.5-x0,fy=my-.5-y0;
     const weights=[(1-fx)*(1-fy),fx*(1-fy),(1-fx)*fy,fx*fy];
     let fraction=0,allocated=0;
     for(let k=0;k<4;k++){
       fraction+=weights[k];const next=Math.round(taken*fraction),n=next-allocated;
       allocated=next;const tx=x0+k%2,ty=y0+(k>>1);
       if(!n||tx<0||tx>=w||ty<0||ty>=h)continue;
       const dest=ty*w+tx;field[i]-=n;field[dest]+=n;received[dest]+=n;
     }
   }
   return {field,received};
 }
 const api={decode,wetField,press,reflect};
 if(typeof module==='object'&&module.exports)module.exports=api;else root.Paper=api;
})(globalThis);
