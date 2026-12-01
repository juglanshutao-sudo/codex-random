import {boardAt, chooseTurn, decode, newGame, play, replay, supported} from './model.mjs';

const get = id => document.getElementById(id);
const board = get('board');
const sides = ['Brass','Moss'];
const mobile = matchMedia('(max-width: 780px)');
const dispatch = document.querySelector('.dispatch');
const replayControls = document.querySelector('.replay');
const manual = document.querySelector('details');

function placeDispatch() {
  (mobile.matches ? replayControls : manual).before(dispatch);
}
mobile.addEventListener('change',placeDispatch);
placeDispatch();
let game = newGame();
let mode = 'cpu';
let point = 0;
let pending = [];
let timer;

function render() {
  const cells = boardAt(game,point);
  const viewing = point !== game.turns.length;
  const side = game.turns.length % 2;
  const cpu = mode === 'cpu' && side === 1 && !game.outcome;
  const canAct = !viewing && !game.outcome && !cpu;
  const need = Math.min(2,cells.filter(x=>x===null).length);
  const path = viewing ? [] : game.outcome?.path ?? [];
  const activeIndex = document.activeElement?.closest('.hex')?.dataset.index;
  const width = game.size * 1.5 - .5;
  const height = game.size * .75 + .25;
  board.style.aspectRatio = `${width} / ${height*1.1547}`;
  const keys = [];
  for (let i=0;i<cells.length;i++) {
    const q = i % game.size;
    const r = Math.floor(i/game.size);
    const piece = cells[i];
    const hand = pending.indexOf(i);
    const button = document.createElement('button');
    button.type = 'button';
    button.className = 'hex';
    button.dataset.index = i;
    button.dataset.empty = !piece;
    if (piece) button.dataset.side = piece.side;
    if (hand>=0) button.dataset.pending = true;
    if (path.includes(i)) button.dataset.path = true;
    button.style.cssText = `left:${100*(q+r*.5)/width}%;top:${100*r*.75/height}%;width:${94/width}%;height:${96/height}%`;
    const material = piece?.material ?? (hand<0 ? null : ['plate','anchor'][hand]);
    const unstable = piece && !supported(cells,game.size,i);
    const coord = `${String.fromCharCode(65+q)}${r+1}`;
    button.setAttribute('aria-label', [coord,piece ? sides[piece.side] : hand>=0 ? 'selected' : 'empty',material,unstable ? 'unsupported' : null].filter(Boolean).join(', '));
    button.setAttribute('aria-disabled', String(!canAct || !!piece));
    button.textContent = material ? material==='anchor' ? '✚' : '○' : coord;
    if (unstable) {
      const dot = document.createElement('small');
      dot.textContent = '!';
      dot.setAttribute('aria-hidden','true');
      button.append(dot);
    }
    button.addEventListener('click', () => {
      if (!canAct || piece) return;
      if (hand>=0) pending = pending.filter(j => j!==i);
      else if (pending.length<need) pending.push(i);
      render();
    });
    keys.push(button);
  }
  board.replaceChildren(...keys);
  if (activeIndex!==undefined) keys[Number(activeIndex)]?.focus();
  get('turn').textContent = viewing ? 'REPLAY' : game.outcome ? 'MATCH COMPLETE' : `TURN ${game.turns.length+1} · ${sides[side].toUpperCase()}`;
  get('state').textContent = viewing ? `After turn ${point}` : game.outcome ?
    game.outcome.winner===null ? 'Draw' : `${sides[game.outcome.winner]} wins` :
    cpu ? 'Moss is planning' : pending.length===0 ? 'Place a plate' : pending.length<need ? 'Place an anchor' : 'Pair ready';
  get('instruction').textContent = viewing ? 'Return to the latest turn to continue.' : game.outcome ?
    game.outcome.winner===null ? 'All sites are occupied.' : 'The winning supported route is highlighted.' :
    cpu ? 'The computer is comparing routes.' : pending.length===need ? need===1 ? 'Commit the last plate.' : 'Commit both sites together.' : 'Select an empty site on the map.';
  get('commit').disabled = !canAct || pending.length!==need;
  if (need===1) get('commit').textContent = 'Commit last plate';
  else get('commit').textContent = 'Commit turn';
  get('clear').disabled = !pending.length;
  get('undo').disabled = !game.turns.length || viewing;
  get('back').disabled = point===0;
  get('ahead').disabled = !viewing;
  get('live').disabled = !viewing;
  get('frame').textContent = `${point} / ${game.turns.length}`;
}

function setGame(next, preserveView = false) {
  const historicalPoint = preserveView && point !== game.turns.length ? point : null;
  clearTimeout(timer);
  game = next;
  point = historicalPoint ?? game.turns.length;
  pending = [];
  render();
  if (!game.outcome && mode==='cpu' && game.turns.length%2===1) {
    timer = setTimeout(() => setGame(play(game,chooseTurn(game)),true),80);
  }
}

get('new').addEventListener('click',() => {
  mode = get('opponent').value;
  get('error').textContent = '';
  setGame(newGame(Number(get('size').value)));
});
get('commit').addEventListener('click',() => setGame(play(game,pending)));
get('clear').addEventListener('click',() => {pending=[];render();});
get('undo').addEventListener('click',() => {
  let target = game.turns.length-1;
  if (mode==='cpu' && target%2===1) target--;
  setGame(replay(game,target));
});
for (const [id,next] of [['back',()=>point-1],['ahead',()=>point+1],['live',()=>game.turns.length]]) {
  get(id).addEventListener('click',() => {point=next();pending=[];render();});
}
get('save').addEventListener('click',() => {
  const url = URL.createObjectURL(new Blob([JSON.stringify(game,null,2)+'\n'],{type:'application/json'}));
  const link = document.createElement('a');
  link.href = url;
  link.download = 'double-bastion-replay.json';
  link.click();
  setTimeout(() => URL.revokeObjectURL(url),1000);
});
get('load').addEventListener('change',async event => {
  const file = event.target.files[0];
  if (!file) return;
  try {
    if (file.size > 32000) throw new Error('Replay exceeds 32 KB.');
    const restored = decode(await file.text());
    mode = 'local';
    get('opponent').value = mode;
    get('size').value = String(restored.size);
    setGame(restored);
    get('error').textContent = '';
  } catch (error) {
    get('error').textContent = `Could not open replay. ${error.message}`;
  } finally {
    event.target.value = '';
  }
});
render();
