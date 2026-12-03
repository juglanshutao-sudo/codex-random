'use strict';
const scenes={
desk:{no:'01',time:'十六点 · 阅档室',title:'那一栏，写着零。',body:[
'你替县档案馆清点旧物的最后一天，有人从门底塞进一封信。信里没有落款，只夹着一张过期船票，背面是小学生的铅笔字。',
'“可以帮我查一查吗？我妈说，那天她坐过船。”',
'白杓渡停航三十年了。你拆开第七十四页，十二月四日，末班船，零客。窗外，卖鱼的人已经开始收秤。你把信压在砚台底下，决定赶在天黑以前，去问一个人。']},
ledger:{no:'02',time:'十六点半 · 值班房',title:'透过一个零。',fact:'ink',body:[
'值班房的窗纸早换成了玻璃。老渡工还坐在原来的位置，给一双湿布鞋垫报纸。听见你说第七十四页，他没有抬头，只用下巴指了指西窗。',
'你举起日报。薄纸透光，“零”的肚子里有一条没盖严的尾巴，是个“六”。那圈墨比别处重，干得也慢。老渡工说，停渡公文前一晚就到了，清晨还有小孩在对岸。',
'“我只改了人次。你看，日期我连碰都没敢碰。”他说完把一张报纸抽出来，展平，又重新折好。']},
shop:{no:'03',time:'十七点 · 收音修理铺',title:'试音用的是乘法表。',fact:'horn',body:[
'老冉把你的船票放在柜台上。台面少了一块玻璃，用当年的赊账簿垫着。蓝纸上有枚朝右的小鱼章，鱼嘴磕了个角。',
'“白杓小学，借手摇扩音器一具。”老冉说何老师嫌装电池慢。点六个名字，电池还没装好就点完了。试话筒时，她冲着满街的空板凳念了一遍七七四十九。',
'你问他老师现在住哪儿。他指着街尾一扇绿色纱门。“别让她在门口站太久。她左脚风湿，这天气，疼得很。”']},
teacher:{no:'04',time:'十七点半 · 绿纱门',title:'一颗扣子朝着里。',fact:'buttons',body:[
'何老师正低着头缝一只蓝布袋，听你念完那封信，就把针别在袖口。袋底有六颗白扣。上船翻向外，到岸翻回来。她让你伸手摸，隔着布数，比用眼睛数慢得多。',
'“那个睡在雨衣里的，到岸都没醒。我两只手抱她，空不出一只去翻扣子。”扣子在你掌心里顶了一下。她活到七十多岁，提袋子时还是硌着。',
'你问能不能登记名字。她给你盛了一碗凉了的银耳汤。“你可以写六个人到了。不要替他们写六个名字。”']},
ferry:{no:'05',time:'十八点 · 渡工灶间',title:'第七只碗。',fact:'bowls',body:[
'你说起赊账条上的小鱼章，老渡工笑了。那枚章是他刻的，原来有尾巴。拿到炉子边烤的时候，鱼尾巴裂了。你又把透光的日报摊在灶台上。',
'灶间上头挂着七只粗瓷碗。那天煮了六碗姜水，还有一碗给何老师。她抱着睡着的孩子，腾不出手，等她终于喝上，汤都凉了。',
'“你要交代是谁动的笔，就写我。”他摘下一只碗，用袖口擦了擦。“孩子该有的那一笔，我欠了这么久。”']},
note:{no:'终 · 甲',time:'归档 · 旁注',title:'页边多出一行。',end:true,body:[
'你把原版日报放回无酸纸套，另订半张便笺，记下了“零”字下面原有笔迹。修订人签的是你自己的名字。',
'几天后，寄信人带母亲来阅档。她们没有翻很久。母亲侧着头，把那页纸对光照了照，像在窗边辨认一件晾了太多年的小衣服。']},
token:{no:'终 · 乙',time:'归档 · 留物',title:'下一双手会摸到。',end:true,body:[
'何老师送你一块边角蓝布和一颗备用的白扣。你把它们缝在证物袋内侧，系上出处标签，又在来信的回执上写好查阅号。',
'翌年开春，柜台上来了个戴眼镜的女人。她隔着证物袋摸了几下，说自己小时候在雨衣里睡够了，一上岸却还装睡。她想让老师多抱她一会儿。']},
correct:{no:'终 · 丙',time:'归档 · 更正',title:'六人到岸。',end:true,body:[
'你展开补录表。日前的日报、鱼章赊账条和扣子口述各占一行。人数填六，姓名栏划线，旁边写着“据当事人约定不作记载”。旧日报连同订锈都留在原位。',
'关门后，你从巷口买了碗银耳汤。这回是热的。何老师舀起一勺，问你信回了没有。你念给她听，回信只有两句。',
'“查到了。你妈妈坐的那一班，六个人都到了。”']},
silence:{no:'终 · 丁',time:'归档 · 待考',title:'一封尚未寄出的信。',end:true,body:[
'你在目录上写下“待考”，把船票夹进信封，连同案卷一并放回柜子。柜门快合拢的时候，你听见信封擦了擦铁皮。',
'你把它重新拿出来，搁进自己抽屉的第一格。下星期的值班表上，还有你一天。']},
signed:{no:'终 · 戊',time:'归档 · 署名',title:'签字的那只手。',end:true,body:[
'老渡工坐在你的位置上，一笔一画，写下改过的字和改字的日子。纸给他的手垫着，微微打颤。最后一横写得很长，像横跨页边的一道小桥。',
'你归档了他的自述。他把家里那只粗瓷碗留给你养水仙。鱼市再开张的时候，一根细白的花茎已经越过碗沿。']}
};
const facts={ink:['日报底字','值班房','薄纸朝光，零字底下是六。'],horn:['小鱼印章','修理铺','扩音器借条盖着缺角的鱼章。'],buttons:['六颗白扣','何老师','六人到岸，依约不录姓名。'],bowls:['灶间的碗','老渡工','他愿意署名说明自己改过日报。']};
const newCase=()=>({version:1,trail:['desk'],mark:0,left:2,learned:[]});
function options(s){
 const id=s.trail.at(-1), k=s.learned, has=f=>k.includes(f);
 const links={
 desk:[['ledger','去值班房核对日报'],['shop','沿街拜访修理铺'],['teacher','向邻居打听何老师'],['silence','把未核实的来信归档']],
 ledger:[...(has('horn')?[['ferry','拿小鱼章问他当年的事']]:[]),['note','保留原页，附上笔迹说明']],
 shop:[...(has('ink')?[['ferry','带着两条证词去敲渡工的门']]:[]),['silence','给来信编上待考号']],
 teacher:[...(has('ink')&&has('horn')?[['correct','引三份证词，更正为六人']]:[]),['token','为下一位查卷人留下物证']],
 ferry:[['signed','请他亲手写一份更改说明'],['note','记下解释，只附注原页']]
 }; return links[id]||[];
}
function advance(s,id){
 if(!options(s).some(([to])=>to===id)) throw Error('这页没有该行动');
 const fact=scenes[id].fact; return {...s,trail:[...s.trail,id],learned:fact&&!s.learned.includes(fact)?[...s.learned,fact]:s.learned};
}
const canRewind=s=>s.left>0&&s.mark<s.trail.length-1;
function rewind(s){if(!canRewind(s))throw Error('此处不能撤回');return {...s,trail:s.trail.slice(0,s.mark+1),left:s.left-1};}
function bookmark(s){if(scenes[s.trail.at(-1)].end)throw Error('已结卷');return {...s,mark:s.trail.length-1};}
// Enumerate real reader actions, including moving the bookmark. A save may only
// restore a state produced by one of these actions, in this exact discovery order.
const stateKey=s=>JSON.stringify([s.trail,s.mark,s.left,s.learned]);
let reachable;
function validSave(o){
 if(!o||o.version!==1||!Array.isArray(o.trail)||o.trail.length>8||!Array.isArray(o.learned)||o.learned.length>Object.keys(facts).length)return false;
 if(!reachable){
   reachable=new Set();
   const queue=[newCase()];
   for(let i=0;i<queue.length;i++){
     const state=queue[i],key=stateKey(state);
     if(reachable.has(key))continue;
     reachable.add(key);
     for(const [next] of options(state))queue.push(advance(state,next));
     if(canRewind(state))queue.push(rewind(state));
     if(state.mark<state.trail.length-1&&!scenes[state.trail.at(-1)].end)queue.push(bookmark(state));
   }
 }
 return reachable.has(stateKey(o));
}
if(typeof module!=='undefined')module.exports={scenes,facts,newCase,options,advance,canRewind,rewind,bookmark,validSave};
