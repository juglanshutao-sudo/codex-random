// The archive opens this experiment after all participating receivers have left the table.
const Workshop = (() => {
  function settings(game, picks, request = {}) {
    const deliveries = game.rounds.flatMap((round, g) => round.orders.map((order, q) => {
      const own = picks[g]?.length === 4;
      return {g, q, target: order.id, chosen: (own ? picks[g] : round.answers)[q], own};
    }));
    const firstMiss = Math.max(0, deliveries.findIndex(d => d.target !== d.chosen));
    const event = Number.isInteger(request.event) && request.event >= 0 && request.event < 12 ? request.event : firstMiss;
    const selected = deliveries[event];
    const inside = game.rounds[selected.g].tags.map(tag => tag.id);
    const outside = Ferry.all.filter(id => !inside.includes(id));
    const cut = inside.includes(request.cut) ? request.cut : inside[0];
    const add = outside.includes(request.add) ? request.add : outside.includes(selected.target) ? selected.target : outside[0];
    return {...selected, event, cut, add, inside, outside};
  }

  function replay(game, {g, cut, add}) {
    const received = game.rounds[g]?.tags.map(tag => tag.id);
    if (!received?.includes(cut) || !Ferry.all.includes(add) || received.includes(add)) throw Error("换签需要一件已见货和一件未见货");
    let manifest = game.archive[g];
    const history = [];
    for (let k = g; k < 3; k++) {
      const original = game.rounds[k];
      const ids = k === g ? received.map(id => id === cut ? add : id) : game.rounds[k-1].next;
      const tags = Ferry.packet(manifest, ids);
      const base = game.seed + (k+1)*3187;
      const learning = Ferry.learn(game.port, game.mode, tags, base+77);
      const receipts = original.orders.map((order, i) => ({
        id: order.id, originalWord: order.word, replayWord: manifest[order.id],
        originalGuess: original.answers[i], replayGuess: Ferry.guess(manifest[order.id], learning, tags, base+i*717+11),
        originalSeen: order.seen, replaySeen: ids.includes(order.id)
      }));
      manifest = learning.map(item => item.word);
      history.push({generation:k+1, inherited:ids.slice(), receipts, names:manifest,
        originalHits:receipts.filter(r => r.originalGuess === r.id).length,
        replayHits:receipts.filter(r => r.replayGuess === r.id).length,
        renamed:Ferry.all.filter(id => game.archive[k+1][id] !== manifest[id])});
    }
    return history;
  }

  function render(game, picks, selection) {
    const x = settings(game,picks,selection), history = replay(game,x);
    const option = (ids,selected,name) => ids.map(id => '<option value="'+id+'"'+(id===selected?' selected':'')+'>'+name(id)+'</option>').join('');
    const code = Ferry.code, describe = id => FerryArt.describe(game.port,id);
    const picture = (id,title) => '<div><small>'+title+'</small>'+FerryArt.icon(game.port,id,describe(id))+'<strong>'+code(id)+'</strong><small>'+describe(id)+'</small></div>';
    const label = id => code(id)+' · '+describe(id);
    const eventLabel = n => '第'+(Math.floor(n/4)+1)+'代 · 信'+(n%4+1)+' · '+game.rounds[Math.floor(n/4)].orders[n%4].word;
    const delta = ['外形','纹饰','封口'].filter((_,i) => Ferry.attrs(x.target)[i] !== Ferry.attrs(x.chosen)[i]);
    const word = (step,id) => {
      const a=game.archive[step.generation][id], b=step.names[id];
      return a===b ? a : a+' → '+b;
    };
    const rows = history.map(s => '<tr><th>第 '+s.generation+' 代</th><td>'+s.originalHits+' → '+s.replayHits+' / 4</td><td>'+s.renamed.length+' / 12</td></tr>').join('');
    const words = history.map(s => '<tr><th>第 '+s.generation+' 代</th><td>'+word(s,x.target)+'</td><td>'+word(s,x.chosen)+'</td></tr>').join('');
    const cases = history[0].receipts.map((r,i) => '<tr><th>'+(i+1)+' · '+r.originalWord+'</th><td>'+code(r.id)+'</td><td>'+code(r.originalGuess)+' → '+code(r.replayGuess)+'</td><td>'+(r.originalSeen?'见':'未')+' → '+(r.replaySeen?'见':'未')+'</td></tr>').join('');
    return '<section id="workshop" aria-labelledby="lab-title"><p class="kicker">开封后的复盘</p><h3 id="lab-title">如果当初换一张签</h3>'+
      '<label>选一封已开封的口信<select id="lab-event" data-lab="event">'+option(Ferry.all,x.event,eventLabel)+'</select></label>'+
      '<div class="pair">'+picture(x.target,'指定货物')+picture(x.chosen,x.own?'你的指认':'模拟指认')+'</div><p>'+(delta.length?'相差的属性：'+delta.join('、'):'外观完全相符。')+'</p>'+
      '<p>只改本代收到的一张图签，再送同样的四件货。后代沿用原先挑的货物，新名字会随交接传下去。</p>'+
      '<div class="pair filters"><label>收回旧签<select id="lab-cut" data-lab="cut">'+option(x.inside,x.cut,label)+'</select></label><label>改寄未见货<select id="lab-add" data-lab="add">'+option(x.outside,x.add,label)+'</select></label></div>'+
      '<h4>模拟原局 → 换签</h4><table class="outcomes"><tr><th>收件人</th><th>送达件数</th><th>变化的货名</th></tr>'+rows+'</table>'+
      '<h4>两件货后来叫什么</h4><table class="outcomes"><tr><th>命名人</th><th>真件 '+code(x.target)+'</th><th>所选 '+code(x.chosen)+'</th></tr>'+words+'</table>'+
      '<details><summary>细看这代四次指认</summary><table class="outcomes"><tr><th>口信</th><th>目标</th><th>指认变化</th><th>见/未变化</th></tr>'+cases+'</table></details><p class="note">两次送达数都来自同一模拟策略。你锁定的个人选择只属于原局。</p></section>';
  }
  return {settings,replay,render};
})();
