import {pools} from './levels.mjs';

const number = gate => String(gate + 1).padStart(2,'0');
const kind = gate => gate[2] === '平' ? '平衡闸' : '满流闸';

export function transferDetails(level, before, after, gate) {
  const [from, to] = level.gates[gate], units = before[from] - after[from];
  const rows = [from, to].map((i) => {
    const blocks = Array.from({length:level.cap[i]}, (_, j) => {
      const state = j<Math.min(before[i], after[i]) ? 'full' :
        j<before[i] ? 'out' : j<after[i] ? 'in' : '';
      return '<i class="'+state+'"></i>';
    }).join('');
    return '<div class="flow-row"><strong>'+pools[i]+'</strong><span>'+before[i]+' → <b>'+after[i]+'</b></span><div class="flow-cells" aria-hidden="true">'+blocks+'</div></div>';
  });
  return '<div class="flow-detail"><strong>'+pools[from]+' → '+pools[to]+' · 转移 '+units+' 格</strong><div class="flow-rows">'+rows.join('')+'</div></div>';
}

export function replayPanel(level, rewind) {
  const {moves,frames,at} = rewind;
  const ticks = Array.from({length:moves.length+1}, (_,i) => '<button data-frame="'+i+'" aria-label="'+(i?'回看第 '+i+' 步':'回看初始水位')+'" aria-pressed="'+(i===at)+'">'+i+'</button>').join('');
  let caption = '初始水位';
  let detail = '<p>按「下一步」查看第一道闸转移的水量。</p>';
  if (at) {
    const gate=moves[at-1];
    caption='第 '+at+' 步 · '+number(gate)+' 号'+kind(level.gates[gate]);
    detail=transferDetails(level,frames[at-1],frames[at],gate);
  }
  return '<div class="replay-label">'+caption+'</div>'+detail+
    '<div class="frame-strip" aria-label="选择回看步骤">'+ticks+'</div>'+
    '<div class="replay-actions"><button class="light" id="prevFrame" '+(!at?'disabled':'')+'>上一步</button><button id="nextFrame" '+(at===moves.length?'disabled':'')+'>下一步</button><button class="light" id="endReplay">返回对局</button></div>';
}
function outcomeText(choice, min) {
  if (choice.distance === null) return '无法抵达';
  if (choice.spare < 0) return '超 '+(-choice.spare)+' 步';
  if (choice.distance === min) return '最短路径';
  return '可在限步内完成';
}

export function branchPanel(level, water, remaining, choices, selected) {
  const best = Math.min(...choices.map(c=>c.distance??Infinity));
  const buttons = choices.map(choice => {
    const g=level.gates[choice.gate];
    return '<button data-branch="'+choice.gate+'" aria-pressed="'+(choice.gate===selected.gate)+'"><span><b>'+number(choice.gate)+'</b> '+pools[g[0]]+' → '+pools[g[1]]+'</span><small>'+outcomeText(choice,best)+'</small></button>';
  });
  const summary=selected.distance===null?'此方向无法再到达目标。':
    '计入第一闸，最快 <b>'+selected.distance+'</b> 步抵达目标，'+
    (selected.spare<0?'会超出预算 <b>'+(-selected.spare)+'</b> 步。':'可余 <b>'+selected.spare+'</b> 步。');
  const path=selected.tail===null?'':('<details class="route-proof"><summary>查看一条最短闸序</summary><div>'+
    [selected.gate,...selected.tail].map(g=>'<span>'+number(g)+'</span>').join('<i>→</i>')+'</div></details>');
  return '<p class="branch-intro">尚余 <b>'+remaining+'</b> 步。选一道闸，比较从这里出发的结局。</p><div class="branch-list">'+buttons.join('')+'</div>'+
    '<div class="branch-title">'+number(selected.gate)+' 号'+kind(level.gates[selected.gate])+' · 推演结果</div>'+
    transferDetails(level,water,selected.after,selected.gate)+'<p class="branch-outcome">'+summary+'</p>'+path+
    '<button id="commitBranch" class="solid">采用此闸 · '+number(selected.gate)+'</button>';
}
