const equal = (from, to) => [from, to, '平'];
const spill = (from, to) => [from, to, '泄'];
const loops = [equal(0,1),spill(1,2),spill(2,0),spill(0,2)];
const splits = [spill(0,1),equal(0,2),equal(1,2),spill(2,0)];
const fourth = [equal(0,1),spill(1,2),equal(2,3),spill(3,0),spill(0,3)];
const chamber = [spill(0,1),equal(1,2),spill(2,0),spill(2,3),spill(3,1),equal(0,3)];
const deep = [equal(0,1),spill(1,2),equal(2,3),spill(3,0),spill(1,3),spill(0,2)];
const last = [equal(0,1),spill(1,2),spill(2,0),equal(2,3),spill(3,1),equal(0,3)];
export const pools = ['泉池','苔池','荷池','竹池'];
export const ordinals = ['一','二','三','四','五','六','七','八'];
export const levels = [
  ['苔门初水','开闸入门','平衡闸顺箭头流出水量差的一半，零头留在上游。',[8,6,4],[8,2,0],[5,3,2],[equal(0,1),equal(1,2),spill(2,0)],3],
  ['荷塘一泄','满流练习','满流闸持续放水，直到来源见底或去向装满。',[9,5,4],[9,0,0],[3,3,3],splits,3],
  ['回泉石径','回流练习','先借一池暂存，再让水回到泉池。',[8,5,3],[8,0,0],[3,3,2],loops,3],
  ['竹影分庭','第四池','竹池也有目标。留心水量差为一的平衡闸。',[10,7,4,5],[10,0,0,2],[4,4,2,2],fourth,3],
  ['双涧留青','迂回水路','先对齐的池水仍可能需要再次开闸。',[10,6,5,4],[8,3,0,2],[4,4,2,3],chamber,3],
  ['环岸月井','环路推演','反复经过同一道闸，可能转移不同水量。',[10,6,5,4],[8,3,0,2],[3,5,2,3],chamber,2],
  ['满庭听雨','深庭推演','大泉池连着两道闸，选择不同出口会改变余量。',[11,7,5,8],[10,2,3,1],[3,7,2,4],last,2],
  ['归水八方','终庭推演','四池共十五格水。让最后一闸合上时，四池各得其数。',[12,7,5,6],[12,0,2,1],[2,4,3,6],deep,2]
].map(([name,lesson,note,cap,start,goal,gates,slack])=>({name,lesson,note,cap,start,goal,gates,slack}));
