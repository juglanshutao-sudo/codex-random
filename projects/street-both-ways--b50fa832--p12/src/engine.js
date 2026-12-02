'use strict';
const Street = (() => {
  const sites = {1:'blue', 4:'bill', 6:'photo'};
  const tokens = Object.values(sites);
  const empty = () => ({place:0,dir:1,stage:'cover',visited:Array(9).fill(0),
    passages:Array(9).fill(0),objects:[],marks:{},first:{},show:false,ending:null});
  const voice = s => s.dir === 1 ? 'd' : 'm';
  function arrive(s) {
    s.visited[s.place] |= s.dir === 1 ? 1 : 2;
    s.passages[s.place]++;
    s.show = false;
  }
  function outside(s) { return s.place+s.dir < 0 || s.place+s.dir > 8; }
  function apply(s, action) {
    if (typeof action !== 'string') throw Error('动作格式有误。');
    if (s.stage === 'cover' && (action === 'D' || action === 'M')) {
      s.dir = action === 'D' ? 1 : -1; s.place = s.dir === 1 ? 0 : 8;
      s.stage='reading'; arrive(s); return s;
    }
    if (s.stage === 'reading') {
      if (action === 'turn') { s.dir *= -1; arrive(s); return s; }
      if (action === 'walk' && !outside(s)) { s.place += s.dir; arrive(s); return s; }
      if (action === 'look' && sites[s.place] && !s.show) {
        const id = sites[s.place];
        if (!s.objects.includes(id)) { s.objects.push(id); s.first[id] = voice(s); }
        s.marks[id] = (s.marks[id] || 0) | (s.dir === 1 ? 1 : 2);
        s.show = true; return s;
      }
      if (action === 'post' && outside(s) && s.visited[4]) { s.stage='post'; return s; }
    }
    if (s.stage === 'post' && action === 'back') { s.stage='reading'; return s; }
    if (s.stage === 'post' && action.startsWith('send-') && tokens.includes(action.slice(5))) {
      s.stage='ended'; s.ending=action.slice(5); return s;
    }
    throw Error('脚印顺序与街道不符。');
  }
  function replay(actions, length=actions.length) {
    if (!Array.isArray(actions) || !Number.isInteger(length) || length<0 || length>actions.length)
      throw Error('无法读取这段行程。');
    const state=empty();
    for(let i=0;i<length;i++) apply(state,actions[i]);
    return state;
  }
  function parse(raw) {
    const book=JSON.parse(raw);
    if (!book || book.work!=='street-both-ways' || book.version!==1 || !Array.isArray(book.actions) || !book.actions.length)
      throw Error('请打开本作品导出的脚印文件。');
    replay(book.actions); return book.actions.slice();
  }
  const pack = actions => JSON.stringify({work:'street-both-ways',version:1,actions});
  function echo(s) {
    if (s.place !== 4) return '';
    const d=s.dir === 1;
    const first = s.objects.find(x => x==='blue' || x==='photo');
    if (first === 'blue') {
      if(s.first.blue==='d' && !d) return '有人从街口带回来一张蓝纸，纸背的小禾两个字朝着我。我的笔迹隔了这么多年，倒比我先认出她。';
      if(s.first.blue==='m' && d) return '那张蓝纸原来经过她的手。我的名字一直有地方可写，只有收这张条子的人没有地方。';
      return d?'蓝纸上的第三把明明题了我的名。她借出去的房间里，也有我能自己打开的那一扇门。':'蓝纸上留有孩子的名字。我答应借的是一晚；她什么时候才能拿回自己的那一晚，我没填。';
    }
    if(first==='photo') {
      if(s.first.photo==='m' && d) return '我像借过她的膝盖，在相片外蹲过一回。纸正面记了一间屋，背面挤着十七个人，门槛上还落着一只鞋。';
      if(s.first.photo==='d' && !d) return '我的孩子看见了相纸边上那只手。她认得我的手，我却到今天才认出她站的地方。';
      return d?'相片里那只小手总在门的边上。纸上给房间留了三行，给门口那个人，一格也没有。':'记得拍照时要往左挪半步。那格空白我也该往左挪半步，把守在家门口的小禾一并写上。';
    }
    if(s.visited[4]===3) return d?'站到母亲刚才站的这一侧，白扣子像只很小的碗。有人吃过饭，连碗底一个姓也没留下。':'从女儿站的那一侧看过去，那个梁字一头系着门，另一头系着她的裤兜。';
    return d?'她签过的每一张纸，家里都夹在账本里。我来找的是对方的名字。':'她们明天一早就要走。空着也好，不欠我们一笔写得出的账。';
  }
  function receipts(actions) {
    const state = empty();
    const visits = [];
    actions.forEach((action, i) => {
      apply(state, action);
      if (state.stage !== 'reading' || state.place !== 4) return;
      if (action === 'walk' || action === 'turn') {
        visits.push({step:i+1, voice:voice(state), echo:echo(state), opened:false});
      } else if (action === 'look') {
        visits[visits.length-1].opened = true;
      }
    });
    return visits;
  }
  return {empty,apply,replay,parse,pack,echo,voice,outside,sites,receipts};
})();
if (typeof module !== 'undefined' && module.exports) module.exports=Street;
