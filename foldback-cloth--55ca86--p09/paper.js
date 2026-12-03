"use strict";
const Paper=(()=>{
  function pickupKit(doc,d) {
    const n=12;
    const text=(x,y,s,size=3,fill="#202a2e")=>`<text x="${x}" y="${y}" font-size="${size}" fill="${fill}">${s}</text>`;
    let strips="",grid="";
    for(let i=0;i<n;i++){
      const y=11+5*i,c=doc.colors[i%2], name="AB"[i%2];
      for(const [x,axis] of [[2,"经"],[96,"纬"]]){
        strips+=`<rect x="${x}" y="${y}" width="86" height="5" fill="${c}" stroke="#333" stroke-width=".16"/><rect x="${x}" y="${y}" width="11" height="5" fill="#fff9e9"/>${text(x+.5,y+3.7,axis+(i+1)+name,2.6)}`;
      }
      grid+=text(10+i*4.3,89,i+1,2.3);
      grid+=text(1,93+(n-1-i)*4.3,i+1,2.6);
      for(let e=0;e<n;e++) grid+=`<rect x="${9+e*4.3}" y="${90+(n-1-i)*4.3}" width="4.3" height="4.3" fill="${d.picks[i].bits[e]?"#233e50":"white"}" stroke="#777" stroke-width=".2"/>`;
    }
    return `<svg xmlns="http://www.w3.org/2000/svg" width="184mm" height="152mm" viewBox="0 0 184 152" font-family="sans-serif">${text(2,8,"经条 / WARP")}${text(96,8,"纬条 / WEFT")}${strips}${text(2,82,"交织表 · 纬 01 从下边开始，左起第 1 经")}${grid}${text(69,95,"深格：提经，纬条从该经条下方穿过。")}${text(69,103,"空格：落经，纬条从该经条上方穿过。")}${text(69,115,"先固定经条的一端，两面都标明 A/B。")}${text(69,123,"每 4 纬形成一图行。完成后定位底边，")}${text(69,131,"绕竖边翻面，检查相同位置的层序。")}<line x1="2" y1="149" x2="52" y2="149" stroke="#222" stroke-width=".4"/>${text(55,150,"校准线 50 mm · 以 100% 打印")}</svg>`;
  }
  function pages(doc) {
    const title=ClothArt.esc(doc.title),d=Weave.draft(doc);
    const header=(name,n)=>`<div class="printhead"><span>双面家书 / FOLDBACK CLOTH</span><span>${n} / 4</span></div><h1>${name}</h1>`;
    const lists=[0,24].map((start,i)=>`<section class="page">${header("双梭逐纬提挑表",i+2)}<p>${title} · 第 ${start+1}–${start+24} 纬。经号按正面左起。提起所列经线，梭子穿入开口，然后落经。</p><table><thead><tr><th>纬</th><th>图行</th><th>梭</th><th>走向</th><th>提起的经线编号</th></tr></thead><tbody>${d.picks.slice(start,start+24).map(p=>`<tr><td>${p.pick}</td><td>${p.row}</td><td>${"AB"[p.shuttle]}</td><td>${p.dir==="L>R"?"→":"←"}</td><td>${p.ends.join(" ")}</td></tr>`).join("")}</tbody></table><p>A 梭用 A 色，B 梭用 B 色。走向均从正面观察。下一纬另起开口。穿综表与逐纬提综组号可另存 CSV。</p></section>`).join("");
    const n=Weave.conflicts(doc).length;
    return `<section class="page">${header("双面织样明信片",1)}${ClothArt.sheet(doc)}<h2>读这张织稿</h2><p>每个图格对应 4 根经线、4 次进纬。经从左到右依次为 A₁ B₁ A₂ B₂。纬从底边开始，两把梭子均从左侧出发，先 A 后 B 各向右穿入，再各向左返回。相同颜色在所属层按平纹交织，异色交点控制上下层。</p><p>本稿共 ${d.shafts} 个独立提综组；可直接按经号手挑。第 2、3 页含完整 48 纬，第 4 页练习左下 3 × 3 图格。数字模型未验证实际压实、边缘处理与成品手感。反面期望与实际织样有 ${n} 格冲突；本册按实际织样输出。</p></section>${lists}<section class="page">${header("剪一枚纸带小样",4)}<p>${title} · 截取正面最左 3 列、最底 3 行。裁下 24 根纸带，按左起 1–12 经排好并固定一端；裁条宽 5 mm、长 86 mm。按下图逐条手挑。可用有色双面纸或在背面补色，轻轻将两层分别聚拢以看清层序。</p>${pickupKit(doc,d)}<p>纸带用于检查交叉点；织物色块的大小仍由纱线密度、打纬和整饰决定。</p></section>`;
  }
  return {pages};
})();
