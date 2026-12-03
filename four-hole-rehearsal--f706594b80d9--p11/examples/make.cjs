const fs=require('node:fs'), path=require('node:path');
const {defaults}=require('../model.js'),guide=require('../guide.js');
for(const [name,p] of [['a6-right',defaults],['a5-left',{...defaults,width:148,height:210,side:'left'}]]){
 fs.writeFileSync(path.join(__dirname,name+'.pdf'),guide(p),'ascii');
}
