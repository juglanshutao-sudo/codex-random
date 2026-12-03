(() => {
  const {editions,radii,sample,artwork,wrap,pulseRects} = Inkphase;
  const $ = s => document.querySelector(s);
  const initial = {e:0,r:2,p:0,d:-1};
  let state;
  function fromHash() {
    const q = new URLSearchParams(location.hash.slice(1));
    function integer(key, allowed) {
      const v=q.get(key);
      return v!==null && /^-?\d+$/.test(v) && allowed(+v) ? +v : initial[key];
    }
    return {e:integer('e',n=>n>=0 && n<3),r:integer('r',n=>n>=0 && n<6),p:integer('p',n=>n>=0 && n<72),d:integer('d',n=>n===1 || n===-1)};
  }
  function score(edition,ring,direction) {
    const blocks=pulseRects(edition,ring,direction,10);
    return '<svg class="score" aria-hidden="true" viewBox="0 0 72 10" preserveAspectRatio="none" shape-rendering="crispEdges">'+blocks+
      '<path d="M '+(state.p+0.5)+' 0v10" stroke="#bd5133" stroke-width=".65"/></svg>';
  }
  $('#editions').innerHTML=editions.map((e,i)=>'<button data-e="'+i+'">'+e.no+' / '+e.name+'</button>').join('');
  function render() {
    const {e,r,p,d}=state, edition=editions[e];
    $('#title').textContent=edition.name; $('#english').textContent=edition.english;
    $('#description').textContent=edition.text;
    $('#plateNo').textContent='PLATE '+edition.no+' / 03';
    $('#workLink').href='workbook.html#'+edition.id;
    $('#svgLink').href='plates/'+edition.id+'.svg';
    document.querySelectorAll('[data-e]').forEach(b=>b.setAttribute('aria-pressed',String(+b.dataset.e===e)));
    document.querySelectorAll('[data-dir]').forEach(b=>b.setAttribute('aria-pressed',String(+b.dataset.dir===d)));
    $('#disc').innerHTML='<g transform="rotate('+p*5*d+')">'+artwork(edition)+'</g>'+
      '<path d="M 0 -67v'+(67-radii[r]-2)+'" stroke="#ad472e" stroke-width=".45" stroke-dasharray="1 1"/>'+
      '<circle cy="-'+radii[r]+'" r="2" fill="none" stroke="white" stroke-width=".8"/><circle cy="-'+radii[r]+'" r="2" fill="none" stroke="#ad472e" stroke-width=".46"/>';
    const rows=$('#rings');
    if(!rows.children.length) {
      rows.innerHTML=radii.map((v,i)=>'<button class="ring" data-r="'+i+'"><span>环 '+(i+1)+'</span><span class="band"></span><span>'+v+' mm</span></button>').join('');
    }
    rows.querySelectorAll('button').forEach((b,i)=>{
      b.setAttribute('aria-pressed',String(i===r)); b.querySelector('.band').innerHTML=score(edition,i,d);
      b.setAttribute('aria-label','选环 '+(i+1)+'，半径 '+radii[i]+' 毫米，当前'+(sample(edition,i,p,d)?'黑':'白'));
    });
    const count=Array.from({length:72},(_,k)=>+sample(edition,r,k,d)).reduce((a,b)=>a+b,0);
    $('#ringInfo').textContent='环 '+(r+1)+' · 有墨 '+count+'/72 格';
    $('#phase').textContent='第 '+String(p).padStart(2,'0')+' 格 · '+p*5+'° · '+(sample(edition,r,p,d)?'黑':'白');
    $('#scrubber').value=p;
    $('#opposite').innerHTML=score(edition,r,-d);
    $('#oppositeInk').textContent=sample(edition,r,p,-d)?'黑':'白';
  }
  function change(patch) {
    Object.assign(state,patch);
    history.replaceState(null,'','#'+new URLSearchParams(state)); render();
  }
  $('#editions').onclick=e=>{const b=e.target.closest('[data-e]');if(b) change({e:+b.dataset.e});};
  $('#rings').onclick=e=>{const b=e.target.closest('[data-r]');if(b) change({r:+b.dataset.r});};
  $('#directions').onclick=e=>{const b=e.target.closest('[data-dir]');if(b) change({d:+b.dataset.dir});};
  $('#prev').onclick=()=>change({p:wrap(state.p-1)}); $('#next').onclick=()=>change({p:wrap(state.p+1)});
  $('#scrubber').oninput=e=>change({p:+e.target.value});
  window.addEventListener('hashchange',()=>{state=fromHash();render();});
  state=fromHash(); render();
})();
