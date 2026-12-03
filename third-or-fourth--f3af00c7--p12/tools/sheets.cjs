// Create a portable human-readable first-move/reply proof sheet from certificates.
const fs=require('node:fs'), path=require('node:path'), H=require('../engine.js'), L=require('../lesson.js');
const dir=path.join(__dirname,'../examples'), studies=require('../studies.js');
const side=n=>n===1?'白':'黑', value=n=>['必败','可和','可胜'][n+1];
const out=['# 四题应对表','','每一组以首手执色为读数视角。表内遍列对方应手，其后各挑一条双方最佳的变化。完整多层证书与本表同目录。',''];
for(const study of studies) {
  const proof=JSON.parse(fs.readFileSync(path.join(dir,study.id+'.json'))), {turn}=H.replay(proof.base);
  out.push('## '+study.title,'',study.goal,'');
  for(const n of proof.branches) {
    out.push('### '+side(turn)+n.move+' · '+value(n.score)+' · '+n.plies+' 手','',
      '| 对方应手 | 首手方结果 | 一条例证（从首手起） | 终局见证 |','| --- | --- | --- | --- |');
    for(const reply of n.replies||[null]) {
      const line=reply?[n.move,...L.principal(reply)]:[n.move], end=H.replay(study.base.concat(line)).end;
      const witness=end.lines.map(l=>l.map(i=>H.cells[i].id).join('–')).join(' / ')||'盘满';
      out.push('| '+(reply?reply.move:'已终局')+' | '+value(reply?-reply.score:n.score)+' | '+line.join(' → ')+' | '+witness+' |');
    }
    out.push('');
  }
}
fs.writeFileSync(path.join(dir,'reply-sheets.md'),out.join('\n')+'\n');
