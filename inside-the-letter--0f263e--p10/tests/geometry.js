const A=require('node:assert/strict'), T=require('../core.js');
const rect=[[10,10],[220,10],[220,200],[10,200]];
const hole=[[70,40],[140,40],[140,120],[70,120]];
const notch=[[10,10],[220,10],[220,180],[140,180],[140,80],[70,80],[70,180],[10,180]];
A.deepEqual(T.spans([rect,hole],50,65),[[10,70],[140,220]]);
A.deepEqual(T.spans([notch],75,90),[[10,70],[140,220]]);
A.deepEqual(T.spans([rect,hole],39,41),[[10,70],[140,220]]);
A.deepEqual(T.spans([rect],25,35),[[10,220]]);
A.throws(()=>T.validateShapes([rect,[[3,3],[6,3],[6,6]]]));
A.throws(()=>T.validateShapes([[[4,4],[140,90],[2,100],[90,2]]]));
for(const shape of [[rect,hole],[notch],[[[10,180],[120,10],[220,180]]]]) {
  for(const size of [6,15,22]) for(const order of ['left','right']) {
    const text='水，光从口沿（经过）。🧑🏽‍🎨\r\n\n茶 Á '.repeat(50);
    const v=T.layout({polys:shape,size,leading:1,text,order});
    A.equal(v.prefix+v.overflow,text);
    for(const r of v.runs) for(let j=0;j<r.part.length;j++) for(const dy of [.01,size/2,size-.01]) for(const dx of [.01,size/2,size-.01]){
      const p=[r.x+j*size+dx,r.top+dy]; A.ok(shape.reduce((inside,poly)=>inside^Number(T.inside(p,poly)),0));
    }
  }
}
console.log('V0 PASS • independent expected spans: rectangle, enclosed hole, notch, shallow boundary crossing; 18 text-conservation / glyph-containment cases; outside and self-crossing rejected.');
