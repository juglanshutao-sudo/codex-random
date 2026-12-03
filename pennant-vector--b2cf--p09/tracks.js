/* Map coordinates have eastward x and southward y; wall corners sit on half cells. */
(function (root) {
  const gate = (axis, at, lo, hi, dir=1, lock="") => ({axis,at,lo,hi,dir,lock});
  const border = points => points.map(([x,y])=>[x-.5,y-.5]);
  const tracks = [
    {id:"larch", name:"落叶松谷", en:"LARCH VALLEY", region:"西坡 · 山麓", lesson:"掌握惯性", tip:"先向右加速。向北收线前，试着早一拍减少向南的速度。", start:[2,8],
      polygon:border([[0,6],[4,6],[4,4],[9,4],[9,2],[14,2],[14,1],[23,1],[23,7],[17,7],[17,9],[12,9],[12,11],[6,11],[6,13],[0,13]]),
      stages:[[gate("x",7.5,3.5,10.5)],[gate("x",14.5,0.5,8.5)],[gate("x",20.5,.5,6.5)]]},
    {id:"split", name:"双旗鞍部", en:"SPLIT SADDLE", region:"北坡 · 鞍部", lesson:"选旗与锁轴", tip:"第一门有两条通道。看清旗牌的 X 或 Y，再决定下一拍要保留哪一轴的转向。", start:[2,9],
      polygon:border([[0,5],[4,5],[4,3],[10,3],[10,1],[23,1],[23,6],[18,6],[18,8],[13,8],[13,10],[9,10],[9,12],[0,12]]),
      stages:[[gate("x",6.5,2.5,6.5,1,"X"),gate("x",6.5,6.5,11.5,1,"Y")],[gate("x",12.5,0.5,7.5,1,"X")],[gate("x",19.5,0.5,5.5)]]},
    {id:"hook", name:"鹰脊折返", en:"KESTREL HOOK",region:"东脊 · 回头弯",lesson:"连续过门",tip:"从下道向东，到尽头向北翻过第四道线，再沿上道向西冲线。高速时一拍可计入两门。", start:[2,10],
      polygon:border([[0,8],[5,8],[5,7],[14,7],[14,6],[16,6],[16,5],[1,5],[1,0],[20,0],[20,1],[23,1],[23,11],[19,11],[19,13],[11,13],[11,12],[0,12]]),
      stages:[[gate("x",6.5,6.5,11.5,1,"Y")],[gate("x",10.5,6.5,11.5,1,"X")],[gate("x",12.5,6.5,12.5,1,"Y")],[gate("y",5.5,15.5,22.5,-1,"X")],[gate("x",9.5,-.5,4.5,-1)],[gate("x",3.5,-.5,4.5,-1)]]}
  ];
  if (typeof module !== "undefined") module.exports=tracks; else root.COURSES=tracks;
})(globalThis);
