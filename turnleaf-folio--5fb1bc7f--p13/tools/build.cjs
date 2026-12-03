const fs=require("node:fs"),path=require("node:path");
const base=path.resolve(__dirname,".."),read=p=>fs.readFileSync(path.join(base,p),"utf8");
const P=require("../src/press.js"),F=require("../src/folio.js");
const Trial=require("../src/trial.js");
const p=JSON.parse(fs.readFileSync(process.argv[2]||path.join(base,"examples/tidebook.json"),"utf8"));
const dest=process.argv[3]?path.resolve(process.argv[3]):base;
const solved=F.solve(p);
if(solved.conflicts.length){console.error(JSON.stringify(solved.conflicts,null,2));process.exit(2);}
fs.mkdirSync(path.join(dest,"exports"),{recursive:true});
const save=(name,data)=>fs.writeFileSync(path.join(dest,name),data);
const edition=require("node:crypto").createHash("sha256").update(JSON.stringify(p)).digest("hex");
const replacements={"__EDITION__":edition,"/*__CSS__*/":read("src/style.css"),"__RECIPE__":JSON.stringify(p).replace(/</g,"\\u003c"),"/*__ENGINE__*/":read("src/folio.js"),"/*__PRESS__*/":read("src/press.js"),"/*__TRIAL__*/":read("src/trial.js").replace(/<\/script/gi,"<\\/script"),"/*__APP__*/":read("src/app.js")};
const html=read("src/shell.html").replace(/__EDITION__|__RECIPE__|\/\*__(?:CSS|ENGINE|PRESS|TRIAL|APP)__\*\//g,marker=>replacements[marker]);
save("index.html",html);save("exports/recipe.json",JSON.stringify(p,null,2)+"\n");
for(const s of ["front","back"]) save("exports/"+s+".svg",P.sheet(p,s));
save("exports/trial.html",Trial.page(p));
save("exports/print.html",P.htmlDocument(p,"print"));save("exports/readings.html",P.htmlDocument(p,"book"));
console.log("Wrote workshop, duplex sheets, recipe and "+p.states.length+" readings to "+dest);
