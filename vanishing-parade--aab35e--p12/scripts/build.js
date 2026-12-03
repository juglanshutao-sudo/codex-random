/* Builds exact A4 SVG sheets and a per-physical-mark, two-stop ledger. */
const fs=require("node:fs"),vm=require("node:vm"),path=require("node:path");
const root=path.resolve(__dirname,".."),ctx=vm.createContext({});
for(const name of ["geometry.js","plate.js","press.js","flat-mat.js"]){
  vm.runInContext(fs.readFileSync(path.join(root,name),"utf8"),ctx,{filename:name});
}
const {Parade:P,Plate:S,Press:T}=ctx;
const checking=process.argv.includes("--check");
function deliver(file,content){
  const target=path.join(root,file);
  if(checking){
    require("node:assert/strict").equal(fs.readFileSync(target,"utf8"),content,file+" differs from source");
  }else{
    fs.mkdirSync(path.dirname(target),{recursive:true});fs.writeFileSync(target,content);
  }
}
function ledger(key){
  const a=P.assemble(key,0),b=new Map(P.assemble(key,1).map(s=>[s.id,s]));
  return "physical_id,band,component,mark,first_person,next_person,path_length_units\n"+a.map(s=>[s.id,s.side,s.kind,s.name,P.labels[s.dest],P.labels[b.get(s.id).dest],P.length(s).toFixed(6)].join(",")).join("\n")+"\n";
}
for(const key of Object.keys(P.editions)){
  for(const mode of ["complete","blank","proof"])deliver("print/"+key+"-"+mode+".svg",T.sheet(key,mode));
  deliver("print/"+key+"-mat.svg",ctx.FlatMat.sheet(key));
  deliver("evidence/"+key+"-ledger.csv",ledger(key));
  for(const phase of [0,1])deliver("evidence/"+key+"-"+phase+".svg",S.svg(key,phase));
}
console.log(checking?"All 14 derived vectors/ledgers match the physical source.":"Built two A4 kits and four parade views.");
