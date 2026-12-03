import assert from 'node:assert/strict';
// V0：无浏览器依赖的小试验；仅考察六杯两手拆分与两只承托。
const base = [0,6,0,0,0,0], hands = [0,0], fallen=[];
const supports=[[],[],[],[0,1],[1,2],[3,4]];
function conserve(){assert.equal([...base,...hands,...fallen].reduce((a,b)=>a+b,0),6);}
function grab(h,n){assert.ok(hands[h]===0&&base[1]>=n);base[1]-=n;hands[h]=n;conserve();}
function place(h,k){assert.ok(hands[h]>0);hands[h]--;if(!base[k]&&supports[k].every(i=>base[i]===1))base[k]++;else fallen.push(1);conserve();}
grab(0,3);grab(1,2);place(0,5);assert.deepEqual(fallen,[1]);
hands[0]+=fallen.pop();conserve();place(0,0);place(1,2);place(0,3);place(1,4);place(0,5);
assert.deepEqual(base,[1,1,1,1,1,1]);assert.deepEqual(hands,[0,0]);console.log(JSON.stringify({experiment:'6-stack 3-2-1, unsupported release and recovery',base,hands,fallen,invariant:6,result:'pass'}));
