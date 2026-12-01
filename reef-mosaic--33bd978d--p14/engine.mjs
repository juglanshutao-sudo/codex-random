// Every playable edge links two dual vertices. -1 denotes the single exterior face.
const key = (a, b) => [a, b].sort((x,y) => x-y).join('-');

function grid(points, rows, cols) {
  const cells = [];
  for (let r = 0; r < rows; r++) {
    for (let c = 0; c < cols; c++) {
      const a = r * (cols + 1) + c;
      cells.push([a, a+1, a+cols+2, a+cols+1]);
    }
  }
  return {points, cells};
}

function compile(id, name, form, values, openings, outline) {
  const {points, cells} = form;
  const edges = [], index = new Map();
  for (const [face, verts] of cells.entries()) {
    for (const [i, a] of verts.entries()) {
      const b = verts[(i + 1) % verts.length], pair = key(a, b);
      if (index.has(pair)) {
        edges[index.get(pair)].faces.push(face);
      } else {
        index.set(pair, edges.length);
        edges.push({a,b,faces:[face], index:edges.length, key:pair});
      }
    }
  }
  const gates = openings.map(pair => key(...pair));
  const faces = cells.map((verts, i) => ({
    id: String.fromCharCode(65+i), verts, value: values[i],
    center: [0,1].map(axis => verts.reduce((sum,v) => sum+points[v][axis],0) / verts.length)
  }));
  const adj = Array.from({length: faces.length + 1}, () => []);
  const sea = faces.length;
  for (const edge of edges) {
    const [a,b = sea] = edge.faces;
    edge.coast = b === sea;
    edge.rock = edge.coast && !gates.includes(edge.key);
    edge.label = 'E' + String(edge.index+1).padStart(2,'0');
    if (edge.rock) continue;
    adj[a].push([b, edge.index]);
    adj[b].push([a, edge.index]);
  }
  return {id,name,points,faces,edges,adj,sea,outline,total:values.reduce((a,b) => a+b,0)};
}

const shoal = grid([
  [137,61],[232,41],[340,51],[420,91],
  [85,138],[203,119],[321,130],[454,150],
  [67,223],[180,204],[300,221],[423,237],
  [113,286],[201,296],[285,283],[370,291]
],3,3);
const ring = {
  points:[[241,46],[366,74],[434,164],[381,252],[258,290],[129,256],[73,155],[139,79],
          [247,114],[323,127],[342,180],[299,223],[220,215],[169,182],[176,138]],
  cells:[[8,9,10,11,12,13,14],[0,1,9,8],[1,2,10,9],[2,3,11,10],[3,4,12,11],
         [4,5,13,12],[5,6,7,14,13],[7,0,8,14]]
};
const strait = grid([
  [90,87],[169,57],[252,81],[334,67],[421,83],
  [57,166],[168,141],[242,178],[331,151],[463,165],
  [88,248],[154,271],[244,254],[341,282],[419,249]
],2,4);
export const BOARDS = [
  compile('shoal','贝壳浅滩',shoal,[2,3,1,1,4,2,3,1,2],[[0,1],[3,7],[11,15],[13,14],[4,8]],[0,1,2,3,7,11,15,14,13,12,8,4]),
  compile('caldera','环礁之眼',ring,[5,1,2,3,1,4,2,3],[[0,1],[2,3],[4,5],[6,7]],[0,1,2,3,4,5,6,7]),
  compile('strait','双湾水道',strait,[3,2,4,1,1,4,2,3],[[0,5],[0,1],[4,9],[13,14],[10,11],[12,13]],[0,1,2,3,4,9,14,13,12,11,10,5])
];

export function initial(board, first = 0) {
  return {walls:board.edges.map(edge => edge.rock ? -2 : -1), owners:board.faces.map(() => -1),
    scores:[0,0], turn:first, done:false, moves:[]};
}
export function legal(board, state) {
  if (state.done) return [];
  return board.edges.filter(e => state.walls[e.index] === -1 && e.faces.some(i => state.owners[i] < 0)).map(e => e.index);
}
export function water(board, walls) {
  const parent = Array(board.sea+1).fill(null), queue = [board.sea];
  parent[board.sea] = {face:-1,edge:-1};
  for (const here of queue) {
    for (const [next, edge] of board.adj[here]) {
      if (parent[next] || walls[edge] !== -1) continue;
      parent[next] = {face:here,edge};
      queue.push(next);
    }
  }
  return parent;
}
export function place(board, state, edgeIndex) {
  const edge = board.edges[edgeIndex];
  if (!Number.isInteger(edgeIndex) || !edge || state.done || state.walls[edgeIndex] !== -1 ||
      !edge.faces.some(i => state.owners[i] === -1)) throw Error('该段礁边不可落子');
  const walls = state.walls.slice(), owners = state.owners.slice(), scores = state.scores.slice();
  walls[edgeIndex] = state.turn;
  const reached = water(board, walls), captured = [];
  for (const [i, face] of board.faces.entries()) {
    if (owners[i] === -1 && !reached[i]) {
      captured.push(i);
      owners[i] = state.turn;
      scores[state.turn] += face.value;
    }
  }
  const move = {edge:edgeIndex,player:state.turn,captured,points:scores[state.turn]-state.scores[state.turn]};
  return {walls,owners,scores,turn:1-state.turn,done:owners.every(i => i !== -1),moves:[...state.moves,move]};
}
export function replay(board, first, moves) {
  return moves.reduce((state, edge) => place(board,state,edge),initial(board,first));
}
export function suggest(board, state) {
  const options = legal(board,state);
  if (!options.length) return null;
  let top = -Infinity, best = options[0];
  const me = state.turn;
  for (const edge of options) {
    const next = place(board,state,edge);
    const replies = legal(board,next);
    let cost = 0;
    for (const reply of replies) cost = Math.max(cost, place(board,next,reply).moves.at(-1).points);
    const rank = next.moves.at(-1).points - cost;
    // Stable, public tie-break changes the CPU's early shape across the three charts.
    const tie = ((edge * 37 + state.moves.length * 17 + board.sea * 7 + me) % 97) / 1000;
    if (rank + tie > top) { top = rank + tie; best = edge; }
  }
  return best;
}

export function pack(board, mode, first, state) {
  return {format:'reef-mosaic/1',board:board.id,mode,first,moves:state.moves.map(m => m.edge)};
}
export function unpack(raw) {
  const board = BOARDS.find(b => b.id === raw?.board);
  if (!board || raw.format !== 'reef-mosaic/1' || ![0,1].includes(raw.first) ||
     !['solo','duo'].includes(raw.mode) || !Array.isArray(raw.moves) || raw.moves.length > board.edges.length)
    throw Error('无法识别的棋谱格式');
  return {board,mode:raw.mode,first:raw.first,state:replay(board,raw.first,raw.moves)};
}

// Show a concrete route in the selected position. For an enclosed pool, reconstruct
// the position immediately before its capture so the lost passage is inspectable.
export function tracePool(board, first, state, faceIndex) {
  if(!Number.isInteger(faceIndex) || faceIndex<0 || faceIndex>=board.sea)throw Error('未知的潮池');
  const captureAt=state.moves.findIndex(m=>m.captured.includes(faceIndex));
  const before=captureAt<0?state:replay(board,first,state.moves.slice(0,captureAt).map(m=>m.edge));
  const tree=water(board,before.walls), steps=[];
  for(let at=faceIndex;at!==board.sea;){
    const link=tree[at];
    if(!link)throw Error('水路无法还原');
    steps.push({from:at,to:link.face,edge:link.edge});
    at=link.face;
  }
  return {steps,cut:captureAt<0?null:state.moves[captureAt].edge,turn:captureAt<0?null:captureAt+1};
}
