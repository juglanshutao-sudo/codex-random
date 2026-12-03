'use strict';
const projectKey='bias-tube-studio.project.v1';
const exampleProject={format:'bias-tube-studio',version:1,unit:'in',side:18,width:2.25,seam:.25,offset:1,pathIndex:0,step:0};
function readProject(raw){
  if(typeof raw!=='string' || raw.length>32768) throw Error('方案文件过大或为空。');
  let doc;
  try{doc=JSON.parse(raw);}catch{throw Error('无法解析 JSON 文件。');}
  if(!doc || doc.format!==exampleProject.format || doc.version!==1)
    throw Error('请选择 Bias Tube Studio 第 1 版方案文件。');
  if(!['in','cm'].includes(doc.unit)) throw Error('方案的长度单位无效。');
  const p=biasPlan(doc);
  const pathIndex=doc.pathIndex ?? 0, step=doc.step ?? 0;
  if(!Number.isSafeInteger(pathIndex) || !p.paths[pathIndex] || !Number.isSafeInteger(step) || step<0 || step>=p.paths[pathIndex].members.length)
    throw Error('保存的追踪位置超出该方案。');
  const {side,width,seam,offset,unit}=doc;
  return {format:exampleProject.format,version:1,unit,side,width,seam,offset,pathIndex,step};
}
function downloadFile(contents,type,name){
  const url=URL.createObjectURL(new Blob([contents],{type}));
  const link=document.createElement('a');
  link.href=url;link.download=name;
  document.body.append(link);link.click();link.remove();
  setTimeout(()=>URL.revokeObjectURL(url),10000);
}
