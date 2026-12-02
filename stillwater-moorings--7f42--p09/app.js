(() => {
 const $=s=>document.querySelector(s), C=Campaign.map(l=>Tides.chart(l.rows));
 const par=C.map(c=>Tides.search(c).route.length), actionName={N:'Row north',E:'Row east',S:'Row south',W:'Row west',H:'Hold'};
 const key='stillwater-moorings.v1', empty=()=>({active:0,routes:[],records:[]});
 function replay(c,route) {
   if(typeof route!=='string')return null;
   let s=Tides.initial(c);const states=[s];
   for(const a of route){s=Tides.step(c,s,a);if(!s)return null; states.push(s);}
   return states;
 }
 function load() {
   const fresh=empty();try{
    const raw=JSON.parse(localStorage.getItem(key));
    if(!raw)return fresh;
    if(Number.isInteger(raw.active)&&C[raw.active])fresh.active=raw.active;
    for(let i=0;i<C.length;i++){
      const route=raw.routes?.[i], best=raw.records?.[i];
      fresh.routes[i]=replay(C[i],route)?route:'';
      const record=replay(C[i],best);
      fresh.records[i]=record&&Tides.won(C[i],record.at(-1))?best:null;
    }
   }catch{}
   return fresh;
 }
 let book=load(), active=book.active, c, route, states, s, message='', unavailable=false;
 function save(){book.active=active;book.routes[active]=route;try{localStorage.setItem(key,JSON.stringify(book));}catch{unavailable=true;}}
 function coord(p){return String.fromCharCode(65+p%c.width)+(Math.floor(p/c.width)+1);}
 function setLevel(i){
   active=i;c=C[i];route=book.routes[i]||'';states=replay(c,route);s=states.at(-1);
   message='Row with the arrows. Hold at a ring to change the tide.';save();render();
 }
 function act(a){
   if(Tides.won(c,s))return;
   const next=Tides.step(c,s,a);
   if(!next){message=a==='H'?'A mooring ring is needed to hold.':'Land or chart edge. Your stroke and tide are unchanged.';render();return;}
   const from=s, delta=s.mail!==next.mail;
   route+=a;s=next;states.push(s);
   message=actionName[a]+(a==='H'?' at '+coord(s.p):' to '+coord(s.entry))+(s.pushed?' · tide carries you to '+coord(s.p):s.drift?' · land stops the drift':'')+'.';
   if(delta)message+=' Letter delivered.';
   if(Tides.won(c,s)){
     if(!book.records[active]||route.length<book.records[active].length)book.records[active]=route;
   }
   save();render();
 }
 function undo(){if(!route.length)return;route=route.slice(0,-1);states.pop();s=states.at(-1);message='Last stroke undone. The earlier tide is restored.';save();render();}
 function render(){
   const l=Campaign[active],done=Tides.won(c,s);
   $('#district').textContent=l.district;$('#name').textContent=l.name;$('#num').textContent=String(active+1).padStart(2,'0');
   $('#turn').textContent=route.length;$('#par').textContent=par[active];$('#best').textContent=book.records[active]?.length??'—';$('#progress').textContent=book.records.filter(Boolean).length+' / '+C.length;
   $('#note').textContent=l.note;$('#phase').innerHTML=s.tide?'◒ &nbsp; Ebb <small>→ Flood next</small>':'◐ &nbsp; Flood <small>→ Ebb next</small>';
   $('#map').innerHTML=Art.chart(c,s,route?{from:states.at(-2).p,entry:s.entry}:null);
   const label=p=>({...{'.':'water','#':'land','D':'berth','M':'mooring','S':'launch mooring','*':'delivery buoy'},'^':'current','>':'current','<':'current','v':'current'})[c.cells[p]];
   $('#chartSvg').setAttribute('aria-label',l.name+'. Boat at '+coord(s.p)+'. '+[...c.cells].map((k,p)=>coord(p)+' '+label(p)+(Tides.flow(k,s.tide)?' '+Tides.flow(k,s.tide):'')).join(', '));
   $('#manifest').innerHTML=c.letters.map((p,j)=>'<li>'+Art.icon((s.mail&(1<<j))?'check':'letter')+'<span>'+l.recipients[j]+(s.mail&(1<<j)?' ✓':'')+'</span><span class="manifest-coord">'+coord(p)+'</span></li>').join('');
   $('#berth').textContent=(done?'Moored at ':s.mail===c.all?'Return to ':'Finish at ')+'berth '+coord(c.dock);
   $('#position').textContent=coord(s.p);$('#undo').disabled=!route.length;$('#hint').disabled=done;
   for(const b of document.querySelectorAll('[data-a]'))b.disabled=done;
   $('#feedback').textContent=(done?'Post delivered. Moored in '+route.length+' strokes.':message)+(unavailable?' Session storage unavailable.':'');
   $('#next').hidden=!done;$('#next').textContent=active===C.length-1?'View chart register →':'Sail next chart →';
 }
 const dlg=$('#dialog');
 function modal(title,html){$('#dialogTitle').textContent=title;$('#dialogBody').innerHTML=html;if(!dlg.open)dlg.showModal();}
 function register(){modal('Chart register','<div class="chart-list">'+Campaign.map((l,i)=>'<button data-chart="'+i+'"><span>'+String(i+1).padStart(2,'0')+'</span><b>'+l.name+'</b><small>'+(book.records[i]?'Best '+book.records[i].length:'Par '+par[i])+'</small></button>').join('')+'</div>');}
 $('#charts').onclick=register;$('#close').onclick=()=>dlg.close();
 dlg.addEventListener('click',e=>{const b=e.target.closest('[data-chart]');if(b){dlg.close();setLevel(Number(b.dataset.chart));}});
 $('#guide').onclick=()=>modal('Field guide','<ol class="guide-list"><li>Row one square north, south, east or west. Solid land and chart edges block a stroke without advancing time.</li><li>On entering a double arrow, drift one extra square in its shown direction. Land stops a drift. A second arrow never chains.</li><li>The tide reverses after a successful stroke. On the launch or a mooring ring, Hold spends a stroke without moving.</li><li>Finish a turn on each letter buoy. Once every letter is delivered, land on the flagged berth.</li></ol><p>Use the arrow keys or WASD, Space to hold and Z to undo. You can also tap an adjacent chart square or use the helm. Get bearing gives one move from your present position.</p>');
 $('#log').onclick=()=>modal('Voyage log',route.length?[...route].map((a,i)=>{const v=states[i+1];return '<div class="log-entry"><b>'+String(i+1).padStart(2,'0')+'</b><span>'+(states[i].tide?'Ebb':'Flood')+' · '+actionName[a]+' · '+coord(states[i].p)+' → '+coord(v.entry)+(v.pushed?' → '+coord(v.p):'')+(v.mail!==states[i].mail?' · Delivered':'')+'</span></div>';}).join(''):'<p>The log begins with your first stroke.</p>');
 $('#restart').onclick=()=>{if(!route.length){message='Already at the launch.';render();return;}modal('Restart this chart?','<p>This voyage will return to the launch. Your personal best is retained.</p><button class="modal-action" id="confirmRestart">Restart voyage</button>');$('#confirmRestart').onclick=()=>{dlg.close();book.routes[active]='';setLevel(active);};};
 $('#hint').onclick=()=>{const hint=Tides.search(c,s).route;message=hint===null?'No route to the berth from here. Undo a stroke to recover.':'Bearing · '+actionName[hint[0]]+'. '+hint.length+' strokes to berth by the shortest route.';render();};
 $('#undo').onclick=undo;$('#next').onclick=()=>active===C.length-1?register():setLevel(active+1);
 for(const b of document.querySelectorAll('[data-a]'))b.onclick=()=>act(b.dataset.a);
 $('#map').onclick=e=>{const svg=$('#chartSvg');const p=new DOMPoint(e.clientX,e.clientY).matrixTransform(svg.getScreenCTM().inverse());const x=Math.floor(p.x/64),y=Math.floor(p.y/64);
 if(x<0||x>=c.width||y<0||y>=c.height)return;
 const dx=x-s.p%c.width,dy=y-Math.floor(s.p/c.width);
 const a=({'0,-1':'N','1,0':'E','0,1':'S','-1,0':'W','0,0':'H'})[[dx,dy].join(',')];
 if(a)act(a);else{message='Tap a square beside the boat, or use the helm.';render();}
 };
 document.addEventListener('keydown',e=>{if(dlg.open||e.ctrlKey||e.metaKey||e.altKey||e.repeat)return;
 const a=({ArrowUp:'N',ArrowRight:'E',ArrowDown:'S',ArrowLeft:'W',w:'N',d:'E',s:'S',a:'W',' ':'H'})[e.key];
 if(e.key===' '&&e.target.closest('button'))return;
 if(a){e.preventDefault();act(a);} else if(e.key.toLowerCase()==='z'){e.preventDefault();undo();}
 });
 $('.legend').innerHTML=[['boat','Boat'],['arrow','Current'],['letter','Post'],['ring','Mooring'],['dock','Berth']].map(([k,n])=>'<span>'+Art.icon(k)+n+'</span>').join('');
 setLevel(active);
})();
