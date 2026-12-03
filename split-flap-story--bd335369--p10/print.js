const score = compileStory(story), total = score.frames.length, pages = Math.ceil(total/8);
const num = n => String(n).padStart(2,"0");
const node = (tag, cls, txt) => {
  const item = document.createElement(tag);
  if (cls) item.className = cls;
  if (txt !== undefined) item.textContent = txt;
  return item;
};
for (let p=0; p<pages; p++) {
  const sheet = node("section","sheet"), head = node("div","sheethead","潮线铁路　／　末班车改站");
  head.append(node("span","","逐帧翻页册　·　"+num(p+1)+" / "+num(pages)));
  const grid = node("div","grid");
  for (let j=0; j<8; j++) {
    const i=p*8+j, f=score.frames[i];
    if (!f) {grid.append(node("div","blank"));continue;}
    const c=node("article","card"), t=node("div","ctop","末班车　21:40");
    t.append(node("b","",num(i+1)+" / "+num(total)));
    const b=node("div","pboard"); Array.from(f.word).forEach(ch=>b.append(node("span","",ch)));
    const foot=node("div","cfoot", f.phase==="return" ? "字轮复位" : f.stop===null ? "正向翻动" : score.stops[f.stop].gloss);
    foot.append(node("em","",(i*story.tickMs/1000).toFixed(2)+" s"));
    c.append(t,b,foot);grid.append(c);
  }
  const foot=node("div","sheetfoot","单面 A4　·　按虚线裁成 95 × 59 mm　·　左侧点线夹订");
  foot.append(node("span","","每卡一拍 / "+story.tickMs+" ms"));
  sheet.append(head,grid,foot,node("div","hint","以 01 为封面，号码递增向下叠放。最后一帧继续向前一齿即可回到开头。"));
  document.querySelector("#sheets").append(sheet);
}
