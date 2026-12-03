const fs=require('node:fs'), path=require('node:path'), H=require('../engine.js');
const raw=require('../evidence/v0-compositions.json');
const names=[
  ['forcing','先手之隙','黑方有六个落点。找出唯一能保证获胜的一手。'],
  ['twin','一子之差','将上题最后一枚白子从 C1 移至 E3。原来的胜着还成立吗？'],
  ['draw','守住平局','黑方已无法取胜。六个落点中，只有一处能守到满盘。'],
  ['cross','交线裁决','白方有两个立即取胜的落点。找出同手形成三连与四连的那一个。']
];
const studies=names.map(([id,title,goal])=>({id,title,goal,base:raw[id].history}));
const root=path.join(__dirname,'..');
fs.writeFileSync(path.join(root,'studies.js'),'const studies = '+JSON.stringify(studies,null,2)+';\nif(typeof module!=="undefined") module.exports=studies;\n');
for(const study of studies){
  const {board,turn}=H.replay(study.base);
  const branches=H.tree(board,turn);
  const proof={format:'third-or-fourth/proof-1',base:study.base,branches};
  fs.writeFileSync(path.join(root,'examples',study.id+'.json'),JSON.stringify(proof)+'\n');
}
