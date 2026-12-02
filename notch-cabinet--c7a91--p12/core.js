/* Binary periodic cells. Source (x,y) rotates clockwise, then wraps by (+dx,+dy). */
(function (scope) {
  'use strict';
  function transform(rows, turn, dx, dy) {
    const n = rows.length;
    const result = Array.from({length:n}, () => new Array(n));
    for (let y=0; y<n; y++) for (let x=0; x<n; x++) {
      let xx=x, yy=y;
      for (let t=0; t<turn; t++) [xx, yy]=[n-1-yy, xx];
      result[(yy+dy)%n][(xx+dx)%n]=rows[y][x];
    }
    return result.map(row=>row.join(''));
  }

  function coverage(rows, size) {
    const n=rows.length, block=n/size;
    const sums=Array(size*size).fill(0);
    for (let y=0; y<n; y++) for (let x=0; x<n; x++) {
      sums[Math.floor(y/block)*size+Math.floor(x/block)] += Number(rows[y][x]);
    }
    return sums;
  }

  function variants(rows, size, rotations, shifts, anchor) {
    const n=rows.length, index=new Map();
    // Full blocks of shift on A amount to a common cyclic shift on both outputs.
    const extent=shifts ? (anchor ? n/size : n) : 1;
    const turns=rotations && !anchor ? 4 : 1;
    for (let turn=0; turn<turns; turn++)
      for (let dy=0; dy<extent; dy++) for (let dx=0; dx<extent; dx++) {
        const sums=coverage(transform(rows,turn,dx,dy),size), key=sums.join(',');
        if (!index.has(key)) index.set(key,{sums,turn,dx,dy});
      }
    return [...index.values()];
  }

  function match(left, right, nativeSize) {
    let best=Infinity, a, b;
    outer: for (const aa of left) for (const bb of right) {
      let distance=0;
      for (let i=0; i<aa.sums.length; i++) distance+=Math.abs(aa.sums[i]-bb.sums[i]);
      if (distance<best) {
        best=distance; a=aa; b=bb;
        if (best===0) break outer;
      }
    }
    return {score:best/(nativeSize*nativeSize), units:best, a,b};
  }

  function compare(a,b,size,rotate=true,shift=true) {
    return match(variants(a,size,rotate,shift,true),variants(b,size,rotate,shift,false),a.length);
  }

  function collection(tiles,size,rotate,shift) {
    const left=tiles.map(t=>variants(t.rows,size,rotate,shift,true));
    const right=tiles.map(t=>variants(t.rows,size,rotate,shift,false));
    const pairs=[];
    for (let i=0;i<tiles.length;i++) for (let j=i+1;j<tiles.length;j++) {
      pairs.push({i,j,...match(left[i],right[j],tiles[i].rows.length)});
    }
    return pairs.sort((a,b)=>a.units-b.units || a.i-b.i || a.j-b.j);
  }

  const core={transform,coverage,variants,match,compare,collection};
  if (typeof module!=='undefined' && module.exports) module.exports=core;
  else scope.Notch=core;
})(globalThis);
