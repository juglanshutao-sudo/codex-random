(function (g) {
  const D=typeof module==='object' && module.exports ? require('./score.js') : g.OrpheumScore;
  const commands=['al','ar','book','role','cl','cr','l0','l1','l2','extra','go'];
  const names={al:'替角左移',ar:'替角右移',book:'温词',role:'换角',cl:'搬椅向左',cr:'搬椅向右',l0:'灯照左岸',l1:'灯照台口',l2:'灯照右岸',extra:'即兴续拍',go:'叫场'};
  const NOTES=['她从火柴盒里抖出一小撮盐。','船夫把一粒盐搁在舌尖，替铃声补了一拍。','她用含着盐的手指在票背写了一个「岸」。'];
  const ECHO=['那粒盐还粘在票角。','报站声带着海盐的味道。','纸上最后一粒盐化了。'];
  const cast={
    li:{name:'黎禾',cap:2,role:0,notes:'剧本替角。以女儿开场，可存两份词；换角只翻外套。'},
    yu:{name:'余汀',cap:1,role:1,notes:'巡演替角。以船夫开场，只存一份词；翻外套换角时同时补满台词。'}
  };
  const YU_REVEALS=['她把自己的名字念成了渡口的乡音。','她用船工收缆的手势，替父亲在票角签了名。','她把末班铃的节拍，敲在回家的桥栏上。'];
  function start(seed=1,player='li'){
    if(!Number.isInteger(seed) || seed<1 || seed>6) throw Error('场号须为 1 至 6 的整数');
    if(typeof player!=='string' || !Object.hasOwn(cast,player)) throw Error('未知的替角人选');
    const side=seed>3?2:0;
    return {seed,player,i:0,board:{a:side,c:side,l:side,b:1,r:cast[player].role},used:[false,false],edge:null,spent:false,improvised:false,echo:false,
      good:0,found:0,lost:0,end:null,log:[],actions:[],pending:[],sheet:D.score(seed)};
  }
  function crew(cmd){return ['al','ar','book','role'].includes(cmd)?0:1;}
  function movement(cmd,board){
    if(!['al','ar','cl','cr'].includes(cmd)) return null;
    const key=cmd[0], from=board[key], to=from+(cmd[1]==='l'?-1:1);
    return {key,to,edge:Math.min(from,to)};
  }
  function denied(s,cmd){
    if(!commands.includes(cmd)) return '未知指令';
    if(s.end) return '演出已散场';
    if(cmd==='go') return '';
    if(cmd==='extra') return s.spent?'本幕已用即兴':!s.used.some(Boolean)?'先调度一位场务':'';
    if(s.used[crew(cmd)]) return '该场务本拍已行动';
    const move=movement(cmd,s.board);
    if(move && (move.to<0 || move.to>2)) return '已到舞台边缘';
    if(move && s.edge===move.edge) return '该路段本拍已被占用';
    if(cmd==='book' && s.board.b===cast[s.player].cap) return '台词储备已满';
    if(cmd[0]==='l' && Number(cmd[1])===s.board.l) return '灯已就位';
    return '';
  }
  function items(q,b){
    const out=[];
    for(const [key,label] of [['a','人'],['c','椅'],['l','灯'],['r','角']]){
      if(key in q) out.push({text:label+'·'+(key==='r'?D.roles[q[key]]:D.zones[q[key]]),ok:q[key]===b[key]});
    }
    if(q.b) out.push({text:'台词×'+q.b,ok:b.b>=q.b});
    if(q.clear) out.push({text:'台口无椅',ok:b.c!==1});
    return out;
  }
  // Each command produces a new state. A saved run contains only checked commands.
  function step(s,cmd){
    const why=denied(s,cmd);
    if(why) throw Error(why);
    const t={...s,board:{...s.board},used:[...s.used],actions:[...s.actions,cmd],pending:[...s.pending,cmd]};
    if(cmd==='extra'){t.spent=true;t.improvised=true;t.used=[false,false];t.edge=null;return t;}
    if(cmd!=='go'){
      t.used[crew(cmd)]=true;
      const move=movement(cmd,t.board);
      if(move){t.board[move.key]=move.to;t.edge=move.edge;}
      if(cmd==='book') t.board.b++;
      if(cmd==='role'){
        t.board.r=1-t.board.r;
        if(s.player==='yu') t.board.b=1;
      }
      if(cmd[0]==='l') t.board.l=Number(cmd[1]);
      return t;
    }
    const beat=s.sheet[s.i], act=Math.floor(s.i/6), missing=items(beat.q,s.board).filter(x=>!x.ok).map(x=>x.text);
    const ok=missing.length===0;
    let line=ok?beat.good:beat.miss;
    if(s.player==='yu' && ok && beat.reveal) line+=YU_REVEALS[act];
    if(s.improvised) line=NOTES[act]+line;
    if(s.echo) line+=ECHO[act];
    if(s.i===17 && ok && s.lost) line+='她留了一行空白，给没能听清的话。';
    t.log=[...s.log,{i:s.i,title:beat.title,ok,reveal:beat.reveal,line,missing,actions:s.pending.slice()}];
    t.good+=Number(ok);t.found+=Number(ok && beat.reveal);t.lost+=Number(!ok && beat.reveal);
    t.board.b=Math.max(0,t.board.b-(beat.q.b||0));
    t.i++;t.used=[false,false];t.edge=null;t.pending=[];t.echo=s.improvised;t.improvised=false;
    if(t.i%6===0)t.spent=false;
    if(t.lost>=2)t.end='loss';
    else if(t.i===18)t.end='win';
    return t;
  }
  function restore(data){
    if(!data || ![1,2].includes(data.version) || !Object.hasOwn(data,'seed') ||
       !Number.isInteger(data.seed) || !Array.isArray(data.actions) || data.actions.length>108) throw Error('无效的提示本文件');
    if(data.version===1 && Object.hasOwn(data,'cast')) throw Error('旧版提示本没有选角字段');
    if(data.version===2 && (!Object.hasOwn(data,'cast') || !Object.hasOwn(cast,data.cast))) throw Error('缺少有效的替角人选');
    return data.actions.reduce(step,start(data.seed,data.version===1?'li':data.cast));
  }
  function pack(s){return {version:2,seed:s.seed,cast:s.player,actions:s.actions.slice()};}
  const api={...D,cast,start,step,denied,items,pack,restore,commands,names};
  if(typeof module==='object' && module.exports) module.exports=api;
  else g.Orpheum=api;
})(globalThis);
