const fs=require('node:fs');
const e=require('./engine'),courses=require('./courses');
const [operation='solve',id='salt',file]=process.argv.slice(2);
try{
  const course=courses.find(c=>c.id===id);
  if(!course)throw Error('线路可选 salt / quarry / exchange');
  if(operation==='solve'){
    const solution=e.solve(course);
    const frames=e.replay(course,solution.actions);
    console.log(JSON.stringify({course:id,...solution,points:frames.map(f=>f.p),steps:solution.actions.length},null,2));
  }else if(operation==='replay'){
    const input=JSON.parse(fs.readFileSync(file,'utf8'));
    if(input.course&&input.course!==id)throw Error('回放与线路不符');
    console.log(JSON.stringify(e.replay(course,input.actions??e.fromPoints(course,input.points)),null,2));
  }else throw Error('用法: node cli.js solve 线路 或 node cli.js replay 线路 文件');
}catch(error){console.error(error.message);process.exitCode=1;}
