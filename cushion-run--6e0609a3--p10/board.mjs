import {WIDTH,HEIGHT,trace,reach,positionAt} from './physics.mjs';
const by=id=>document.getElementById(id);
const circle=(x,y,r,attrs='')=>`<circle cx="${x}" cy="${y}" r="${r}" ${attrs}/>`;
const diamond=(x,y)=>`<path d="M${x} ${y-3.5}l3.5 3.5 -3.5 3.5 -3.5 -3.5z" fill="#d1b78b"/>`;
export function surface(){
 let marks='';
 for(let x=100;x<WIDTH;x+=100) for(const y of [-16,436]) marks+=diamond(x,y);
 for(let y=105;y<HEIGHT;y+=105) for(const x of [-16,816]) marks+=diamond(x,y);
 for(const x of [-15,815]) for(const y of [-15,435]) marks+=circle(x,y,3.6,'fill="#c3ac7e" stroke="#4d392a"')+`<path d="M${x-1.7} ${y+1.7}l3.4 -3.4" stroke="#574838"/>`;
 by('surface').innerHTML=`<rect x="-27" y="-27" width="854" height="474" rx="19" fill="#302c24"/><rect x="-25" y="-25" width="850" height="470" rx="17" fill="url(#wood)" stroke="#967861" stroke-width="1.4"/><rect x="-25" y="-25" width="850" height="470" rx="17" fill="url(#grain)"/><rect x="-8" y="-8" width="816" height="436" rx="11" fill="#11372b" stroke="#302e25" stroke-width="2"/><rect width="800" height="420" rx="2" fill="url(#felt)"/><rect width="800" height="420" fill="url(#weave)"/><path d="M-5 420V-5H804" stroke="#658069" stroke-width="2" fill="none" opacity=".8"/>${marks}
 <g fill="none" stroke="#e0e2b4" opacity=".18"><path d="M170 1v418" stroke-dasharray="4 5"/><path d="M170 127a83 83 0 0 0 0 166"/><circle cx="400" cy="210" r="57"/><circle cx="400" cy="210" r="51" stroke-dasharray="1 6"/></g><g transform="translate(400 211)" opacity=".15" fill="#e0e2b4" text-anchor="middle"><text y="8" font-family="Georgia,serif" font-size="42" font-weight="bold" font-style="italic">CR</text><path d="M-20 17h40v1h-40z"/></g>`;
}
export function furniture(level){
 let s='';
 for(const h of level.holes||[]){
   s+=circle(h.x,h.y,h.r+5,'fill="url(#holeStripe)" stroke="#3a3828" stroke-width="1.4"')+circle(h.x,h.y,h.r,'fill="#102a24" stroke="#663f2f" stroke-width="3"')+circle(h.x,h.y+3,h.r-5,'fill="#0b211c"');
 }
 for(const p of level.posts||[]){
   s+=circle(p.x+2,p.y+4,p.r+1,'fill="#102a22" opacity=".65"')+circle(p.x,p.y,p.r,'fill="url(#post)" stroke="#493d2a" stroke-width="2"')+circle(p.x,p.y,p.r-5,'fill="none" stroke="#dac292" stroke-width="1" opacity=".7"')+circle(p.x,p.y,3,'fill="#d8b484" stroke="#76543b"');
 }
 for(const b of level.bars||[]){
   const line=(color,width,dy=0)=>`<path d="M${b.a.x} ${b.a.y+dy} L${b.b.x} ${b.b.y+dy}" stroke="${color}" stroke-width="${width}" stroke-linecap="round"/>`;
   s+=line('#19382b',b.r*2+2,3)+line('#63452e',b.r*2)+line('#aa7950',b.r*2-4)+line('#cc9c6f',1.5);
 }
 by('furniture').innerHTML=s;
}
export function drawTargets(level,next){
 by('targets').innerHTML=level.targets.map((t,i)=>{
   const done=i<next,active=i===next;
   const ring=active?'#f5c467':done?'#87aa89':'#123b32';
   const ink=active?'#513513':done?'#b2c9a8':'#f4eed0';
   return `<g transform="translate(${t.x} ${t.y})">
   ${active?circle(0,0,27,'fill="none" stroke="#ffe1a1" opacity=".8" stroke-width="1.2" stroke-dasharray="4 5"'):''}
   ${circle(1,3,t.r+2,'fill="#123d2c" opacity=".65"')}${circle(0,0,t.r+1,'fill="'+ring+'" stroke="'+ink+'" stroke-width="2"')}${circle(0,0,t.r-3,'fill="none" stroke="'+ink+'" opacity=".6"')}
   ${!done&&!active?'<path class="future-frame" d="M-13 -23h-10v10 M13 -23h10v10 M-13 23h-10v-10 M13 23h10v-10" fill="none" stroke="#e8e5be" stroke-width="2.4"/>':''}
   <text class="target-number" y="1" text-anchor="middle" dominant-baseline="middle" font-family="Georgia,serif" font-size="22" font-weight="bold" fill="${ink}">${done?'✓':i+1}</text>
   ${t.bank&&!done?'<path class="bank-symbol" d="M0 -40l7 7 -7 7 -7 -7z" fill="#ffdfa0" stroke="#37583f"/>':''}</g>`;
 }).join('');
}
export function drawBall(pos){
 by('ball').innerHTML=circle(pos.x+2,pos.y+4,11,'fill="#15382e" opacity=".7"')+circle(pos.x,pos.y,11,'fill="url(#cue)" stroke="#5d6550" stroke-width="1"')+circle(pos.x-3,pos.y-3,1.9,'fill="#fffef6"');
}
export function drawAim(level,pos,angle,power,next){
 const distance=Math.min(230,reach(power));
 const preview=trace({...level,targets:[],holes:[]},pos,next,angle,power,distance);
 const end=positionAt(preview,preview.distance);
 const rad=angle*Math.PI/180,dx=Math.cos(rad),dy=-Math.sin(rad);
 const tail=Math.max(0,Math.min(87,dx>0?(pos.x-2)/dx:dx<0?(WIDTH-2-pos.x)/-dx:Infinity,dy>0?(pos.y-2)/dy:dy<0?(HEIGHT-2-pos.y)/-dy:Infinity));
 by('aim').innerHTML=`<polyline points="${preview.points.map(p=>p.x+','+p.y).join(' ')}" fill="none" stroke="#f6e8c0" stroke-opacity=".9" stroke-width="2.2" stroke-dasharray="5 7"/>${circle(end.x,end.y,3,'fill="#f8ebc9"')}${tail>25?`<g transform="translate(${pos.x} ${pos.y}) rotate(${-angle})"><path d="M-${tail} -3.6L-18 -1.7v3.4L-${tail} 3.6Z" fill="#e6bb7a" stroke="#6d5737" stroke-width="1"/><path d="M-22 -1.8h4v3.6h-4z" fill="#b4d4cf"/></g>`:''}`;
}
export function drawTrail(turn,d){
 const points=turn.points.filter(p=>p.d<d);points.push(positionAt(turn,d));
 by('aim').innerHTML=`<polyline points="${points.map(p=>p.x+','+p.y).join(' ')}" fill="none" stroke="#f8db89" stroke-width="2.5" stroke-opacity=".8" stroke-dasharray="5 4"/>`;
}

export function drawContact(turn,step){
 drawTrail(turn,step.d);
 const trail=by('aim'),ghost=document.createElementNS('http://www.w3.org/2000/svg','polyline');
 ghost.setAttribute('points',turn.points.map(p=>p.x+','+p.y).join(' '));
 ghost.setAttribute('fill','none');ghost.setAttribute('stroke','#e4e6c8');ghost.setAttribute('stroke-width','2');
 ghost.setAttribute('stroke-dasharray','2 7');ghost.setAttribute('opacity','.5');trail.prepend(ghost);
 const pos=positionAt(turn,step.d);
 drawBall(pos);
 by('contact-pin').innerHTML=`<g transform="translate(${pos.x} ${pos.y})"><circle r="18" fill="none" stroke="#fff7d3" stroke-width="2"/><path d="M-24 0h5m38 0h5M0 -24v5m0 38v5" stroke="#fff7d3" stroke-width="3"/></g>`;
}
