(function(){
const M=window.VeneerModel,G=window.VeneerGeometry;
const esc=v=>String(v).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const fmt=v=>(v>=0?'+':'')+v.toFixed(3);
function cross(x,y){return '<path d="M'+(x-2)+' '+y+'h4m-2 -2v4" fill="none" stroke="black" stroke-width=".18"/>';}
function ink(s,role,warnings){
 const back=s.back,xy=p=>[back?M.W-p[0]:p[0],p[1]];
 const marks=[[3,3],[M.W-3,3],[3,M.H-3]].map(xy).map(p=>cross(...p)).join('');
 let shapes=s.regions.map(r=>{
  const p=r.points.map(xy),c=p.reduce((a,v)=>[a[0]+v[0]/p.length,a[1]+v[1]/p.length],[0,0]);
  const a=G.seenAngle(r.grain,back);
  return '<g data-edge="'+r.id+'"><polygon points="'+p.map(v=>v.join(',')).join(' ')+'" fill="none" stroke="#222" stroke-width=".19"/><text x="'+c[0]+'" y="'+c[1]+'" text-anchor="middle" font-size="1.65">'+r.id+'</text>'+
  (role==='insert'?'<path d="M-2 0h4m-1 -.6 1 .6-1 .6" fill="none" stroke="#555" stroke-width=".15" transform="translate('+c[0]+' '+(c[1]+.9)+') rotate('+a+')"/>':'')+'</g>';
 }).join('');
 const warningMarks=warnings.map(w=>{const [x,y]=xy(w.point);return '<circle data-risk="'+w.kind+'" cx="'+x+'" cy="'+y+'" r="2" fill="none" stroke="#963c24" stroke-dasharray=".7 .4" stroke-width=".35"/>';}).join('');
 return '<svg xmlns="http://www.w3.org/2000/svg" width="148mm" height="96mm" viewBox="-6 -6 148 96"><rect width="136" height="84" fill="white" stroke="black" stroke-width=".2"/>'+marks+shapes+warningMarks+'</svg>';
}
function paper(s){
 const c=s.cal,f=G.fit(c),warnings=M.issues(s),face=s.back?'背面镜像':'正面',gr=a=>G.seenAngle(a,s.back)+'°',pname=esc(s.name);
 const common='<p>'+face+' · '+(c.stack==='base'?'底板在上':'嵌片在上')+' · '+(c.flush==='back'?'胶面齐平':'表面齐平')+' · 板面 136 × 84 mm</p>';
 const ruler='<svg xmlns="http://www.w3.org/2000/svg" width="63mm" height="12mm" viewBox="0 0 63 12"><path d="M2 7h50m-50 -2v4m50 -4v4" stroke="black" fill="none" stroke-width=".25"/><text x="24" y="5" font-size="2.6">50 mm</text></svg>';
 function page(n,title,inside){return '<section><small>木纹嵌片台 / VENEER PAIRS · '+n+'</small><h1>'+title+'</h1><h2>'+pname+'</h2>'+inside+'<footer>'+ruler+'<p>以实际尺寸 100% 打印。用尺测量 50 mm 标线后转印。</p></footer></section>';}
 let pages=['base','insert'].map((role,i)=>page(i+1,role==='base'?'底板孔位稿':'嵌片套准稿',common+ink(s,role,warnings)+'<p>实线为同一叠切中心路径，套准三个十字。'+(role==='base'?'保留轮廓外侧，底板纹向 '+gr(s.baseGrain)+'。':'保留轮廓内侧，箭头为该面木纹轴。')+'</p><p>在此视图按轮廓顺时针行进，刀路向深处偏向'+G.side(c,s.back)+'侧（以行进方向为基准）。</p><p>'+(warnings.length?'圈记风险 '+warnings.length+' 处。'+warnings.slice(0,2).map(w=>M.warnText(w,s.back)).join('；')+'。详见本册风险清单。':'')+'</p>'));
 // For a clockwise edge in screen coordinates, exterior is left. Geometry.side
 // names the blade's offset with respect to the canonical traversal, which reverses on a mirrored sheet.
 pages[0]=pages[0].replace('在此视图按轮廓顺时针行进','按本图'+(s.back?'逆':'顺')+'时针行进');
 pages[1]=pages[1].replace('在此视图按轮廓顺时针行进','按本图'+(s.back?'逆':'顺')+'时针行进');
 const circle=('<svg xmlns="http://www.w3.org/2000/svg" width="100mm" height="48mm" viewBox="0 0 100 48">'+[0,50].map((dx,i)=>'<g transform="translate('+dx+' 0)"><rect x="4" y="4" width="40" height="34" fill="none" stroke="black" stroke-width=".16"/><circle cx="24" cy="21" r="12" fill="none" stroke="black" stroke-width=".2"/>'+cross(7,7)+cross(41,35)+'<text x="4" y="44" font-size="3">'+(i?'嵌片 / F-C':'底板 / F-C')+'</text></g>').join('')+'</svg>');
 pages.push(page(3,'校准试片 · Ø 24 mm',common+circle+'<p>从同批余料套准两片，追踪同一条圆。把嵌片装入底孔，把选定面放平。在同平面记录（孔直径 − 嵌片直径）÷ 2；正值为间隙，负值为过盈。</p><table>'+[['底板 / 嵌片',c.baseT+' / '+c.inlayT+' mm'],['垫片',c.spacer+' mm'],['倾角 / 深处倾向',c.angle+'° / '+(c.slope==='out'?'轮廓外':'轮廓内')],['切缝输入',c.kerf+' mm · '+(c.plane==='normal'?'锯片法向':'板面水平')],['水平切缝 / 横向补偿',f.k.toFixed(3)+' / '+f.delta.toFixed(3)+' mm'],['预测单边间隙',fmt(f.gap)+' mm'],['实测单边间隙',c.observation===null?'________________ mm':fmt(c.observation)+' mm']].map(row=>'<tr><th>'+row[0]+'</th><td>'+row[1]+'</td></tr>').join('')+'</table>'));
 const list=[{id:'BASE',name:'底板毛坯',wood:s.base,grain:s.baseGrain,mm:M.W*M.H},...s.regions.map(r=>({...r,mm:Math.abs(G.area(r.points))}))];
 for(let start=0;start<list.length;start+=20){
  pages.push(page(pages.length+1,'木皮与纹向清单',common+'<p>面积为名义投影面积，采购余量与锯缝另计。角度按本图页面从水平向右顺时针量取。</p><table><tr><th>编号 / 分区</th><th>木皮</th><th>纹向</th><th>面积 mm²</th></tr>'+list.slice(start,start+20).map(r=>'<tr><td>'+r.id+' · '+esc(r.name)+'</td><td>'+M.species[r.wood][0]+'</td><td>'+gr(r.grain)+'</td><td>'+r.mm.toFixed(1)+'</td></tr>').join('')+'</table>'));
 }
 for(let start=0;start<warnings.length;start+=18){
  const items=warnings.slice(start,start+18).map((w,i)=>'<tr><td>'+(start+i+1)+'</td><td>'+M.warnText(w,s.back)+'</td></tr>').join('');
  pages.push(page(pages.length+1,'轮廓风险清单',common+'<p>坐标自本图左上起，以毫米计。融合表示两孔相交，相接表示余料为零。板边标记表示实体偏移抵到或穿出毛坯。</p><table>'+items+'</table>'));
 }
 const records=s.trials||[];
 for(let start=0;start<records.length;start+=6){
  const rows=records.slice(start,start+6).map((r,i)=>'<tr><th>#'+(start+i+1)+' '+esc(r.label||'试片')+'</th><td>'+fmt(r.predicted)+'</td><td>'+fmt(r.observed)+'</td><td>'+fmt(M.residual(r))+'</td></tr><tr><td colspan="4">'+M.conditionsText(r.conditions)+'<br>'+esc(r.at||'旧版时间未记录')+'</td></tr>').join('');
  pages.push(page(pages.length+1,'试片测量历史','<p>残差为实测减预测。'+M.trend(records)+'</p><table><tr><th>试片</th><th>预测 mm</th><th>实测 mm</th><th>残差 mm</th></tr>'+rows+'</table>'));
 }
 return '<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>'+pname+' · 等大定位稿</title><style>@page{size:A4 portrait;margin:0}*{box-sizing:border-box}body{margin:0;color:#202722;font:11pt/1.6 Arial,"Noto Sans CJK SC",sans-serif;background:#e6e7e1}section{background:white;width:210mm;height:297mm;margin:5mm auto;padding:17mm 18mm;position:relative;break-after:page}section:last-child{break-after:auto}h1{font:24pt serif;margin:4mm 0 1mm}h2{font-size:14pt;margin:0}small,footer{color:#435144}th,td{border-bottom:1px solid #b3b8ac;text-align:left;padding:1.2mm 2mm;font-size:10pt}table{width:100%;border-collapse:collapse}footer{position:absolute;bottom:10mm;left:18mm;font-size:9pt}footer p{margin:0}@media print{body{background:white}section{margin:0}}</style>'+pages.join('')+'</html>';
}
window.VeneerPrint={paper,esc,fmt};
})();
