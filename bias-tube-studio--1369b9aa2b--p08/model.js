/* Lengths have a single common unit. Coordinates are in the pressed, bias-horizontal frame. */
(function (root) {
  'use strict';
  function plan({side, width, seam, offset}) {
    if (![side,width,seam,offset].every(Number.isFinite)) throw Error('请填全四个数值。');
    if (side <= 0 || width <= 0 || seam <= 0) throw Error('方布边长、裁条宽度和缝份都须大于零。');
    if (side > 1e7 || Math.min(width,seam)<1e-8) throw Error('尺寸超出制图精度。请核对当前单位。');
    if (3*seam >= side) throw Error('缝份占尽了缝线之间的布面。请减小缝份或增大方布。');
    if (!Number.isSafeInteger(offset)) throw Error('错位行数须为整数，可以为负数。');
    const edge = side-seam;
    const depth = edge/Math.SQRT2;
    const span = (edge-2*seam)*Math.SQRT2;
    const rows = Math.floor(depth/width+1e-11);
    if (rows < 1) throw Error('裁条比可用布面宽。请缩窄裁条或增大方布。');
    if (rows > 100) throw Error('此编号裁图最多容纳 100 行。请增大裁条宽度。');
    const remnant = Math.max(0,depth-rows*width);
    function at(boundary) {
      const y = boundary*width;
      return {y, left:y+Math.SQRT2*seam, right:y+Math.SQRT2*(edge-seam)};
    }
    const marks = Array.from({length:rows+1},(_,i)=>at(i));
    const pairs = [];
    for(let r=0;r<=rows;r++){
      const l=r+offset;
      if(l>=0 && l<=rows) pairs.push({r,l,along:r*width*Math.SQRT2,to:l*width*Math.SQRT2});
    }
    const paths = [];
    const visited = new Set();
    for(let row=1;row<=rows;row++){
      const previous=row-offset;
      if(offset!==0 && previous>=1 && previous<=rows) continue;
      let current=row;
      const members=[];
      while(current>=1 && current<=rows && !visited.has(current)){
        visited.add(current);members.push(current);current+=offset;
      }
      paths.push({members,closed:offset===0});
    }
    return {side,width,seam,offset,edge,depth,span,rows,remnant,marks,pairs,paths,
            budget:rows*span,ceiling:side*side/width};
  }
  if(typeof module!=='undefined' && module.exports) module.exports=plan;
  root.biasPlan=plan;
})(globalThis);
