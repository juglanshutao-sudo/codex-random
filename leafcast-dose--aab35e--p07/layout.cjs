"use strict";

// Packed vat-local bit planes keep loss and complete intended leaf envelopes distinct.
const planes = Symbol("registered leaf planes");
function bitAt(bits, i) { return bits && ((bits[i >>> 3] >>> (i & 7)) & 1); }
function setBit(bits, i) { bits[i >>> 3] |= 1 << (i & 7); }
function event(code, ids) {
  return {code,leaves:ids,count:0,first_px:null,bounds_px:null};
}
function record(e,x,y) {
  if (!e.count++) {
    e.first_px=[x,y]; e.bounds_px=[x,y,x,y];
  } else {
    const b=e.bounds_px;
    b[0]=Math.min(x,b[0]); b[1]=Math.min(y,b[1]); b[2]=Math.max(x,b[2]); b[3]=Math.max(y,b[3]);
  }
}
function mapLeaf(id, frame, mask, placement, envelope) {
  const {w,h}=frame, bytes=Math.ceil(w*h/8);
  const loss=new Uint8Array(bytes), shape=envelope ? new Uint8Array(bytes) : null;
  const dx=placement?.dx_px ?? 0, dy=placement?.dy_px ?? 0;
  const outside=event("outside_vat",[id]), missing=event("loss_outside_footprint",[id]);
  let shapePx=0;
  if (envelope && (mask.width !== envelope.width || mask.height !== envelope.height))
    throw Error(id+" placement.footprint — 叶轮廓与缺损掩模须有相同图像尺寸。");
  for (let row=0; row<mask.height; row++) {
    for (let col=0; col<mask.width; col++) {
      const localX=col-frame.x, localY=row-frame.y;
      const source=row*mask.width+col;
      const inRoi=localX>=0 && localY>=0 && localX<w && localY<h;
      const hole=inRoi && mask.bits[source]==="1";
      const leaf=envelope?.bits[source]==="1";
      if (!hole && !leaf) continue;
      const x=localX+dx, y=localY+dy;
      if (leaf) shapePx++;
      if (hole && shape && !leaf) record(missing,x,y);
      if (x<0 || y<0 || x>=w || y>=h || (leaf && !inRoi)) { record(outside,x,y); continue; }
      const i=y*w+x;
      if (hole) setBit(loss,i);
      if (leaf) setBit(shape,i);
    }
  }
  const problems=[outside,missing].filter(e=>e.count);
  if (shape && !shapePx) problems.push(event("empty_footprint",[id]));
  return {id,dx_px:dx,dy_px:dy,footprint:placement?.footprint ?? null,shape_px:shapePx,loss,shape,problems};
}
function intersect(code,a,b,A,B,w) {
  if (!A || !B) return null;
  const e=event(code,[a,b]);
  for (let byte=0;byte<A.length;byte++) {
    let common=A[byte]&B[byte];
    while (common) {
      const lowest=common & -common, i=byte*8+(31-Math.clz32(lowest));
      record(e,i%w,Math.floor(i/w)); common ^= lowest;
    }
  }
  return e.count ? e : null;
}
function inspectLayout(leaves,frame) {
  const issues=[];
  leaves.forEach((a,index)=>{
    issues.push(...a.problems);
    if (!a.shape && leaves.length>1) issues.push(event("missing_footprint",[a.id]));
    for (let j=0;j<index;j++) {
      const b=leaves[j];
      const shape=intersect("footprint_overlap",b.id,a.id,b.shape,a.shape,frame.w);
      const loss=intersect("loss_overlap",b.id,a.id,b.loss,a.loss,frame.w);
      if (shape) issues.push(shape);
      if (loss) issues.push(loss);
    }
  });
  for (const e of issues) {
    e.area_cm2=e.count*frame.cm2_per_px;
    if (e.first_px) e.first_cm=[e.first_px[0]*frame.x_cm_per_px,e.first_px[1]*frame.y_cm_per_px];
  }
  return {coordinates:"vat-local; zero-based pixel cells from top left; bounds inclusive",
    coverage:leaves.every(leaf=>leaf.shape) ? "full-footprints" : leaves.length===1 ? "single-loss-only" : "incomplete",
    placements:leaves.map(({id,dx_px,dy_px,footprint,shape_px})=>({id,dx_px,dy_px,footprint,shape_px})),
    issues,ok:issues.length===0,[planes]:leaves};
}
const advice={
  outside_vat:"轮廓或损区越界；核对局部裁框，移动纸叶或换槽。",
  loss_outside_footprint:"缺损落在本叶轮廓外；重核预定补齐边界。",
  empty_footprint:"轮廓为空；检查 P1 极性。",
  missing_footprint:"缺少完整纸叶轮廓；录入 placement 与同尺寸 footprint。",
  footprint_overlap:"纸叶轮廓重叠；调整 placement 的 dx_px / dy_px 或拆槽。",
  loss_overlap:"两叶缺损重复占用同一格；核对掩模与平移。"
};
function describeIssue(e) {
  return e.code+"  "+e.leaves.join(" × ")+"  "+(e.first_px ? e.count+" px，首格 ("+e.first_px.join(",")+")；" : "")+advice[e.code];
}
module.exports={planes,bitAt,mapLeaf,inspectLayout,describeIssue};
