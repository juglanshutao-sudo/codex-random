"use strict";

const NightPair = {
  walk(reference, n, node) {
    const get = id => document.getElementById(id), events = reference.events;
    const state = Night.read(Night.make(events.slice(0,n)));
    get("stepPrev").disabled = n === 0;
    get("stepNext").disabled = n === events.length;
    get("walkCount").textContent = n+" / "+events.length+" 步";
    let action = "从首站原作起步";
    if (n) {
      const [op,a,b] = events[n-1];
      switch(op) {
        case "station": action = "抵达"+Night.poems[a].place; break;
        case "book": action = "换入"+Night.books[a].theme+"册"; break;
        case "whole": action = "全篇拨到 "+Night.signed(a)+" 格"; break;
        case "line": action = "第 "+(a+1)+" 行拨到 "+Night.signed(b)+" 格"; break;
        case "pin": {
          const t = Night.trace(state,a,b);
          action = "第 "+(a+1)+" 行"+(t.pinned?"钉住":"松开")+"「"+t.word+"」"; break;
        }
        case "take": action = "第 "+(a+1)+" 行取入「"+Night.trace(state,a,b).word+"」"; break;
      }
    }
    get("stepAction").textContent = action+" · "+Night.poems[state.station].title;
    get("stepText").replaceChildren(...Night.text(state).map(line => node("p",line)));
  },
  render({reference, name, state, events, node, button, take}) {
    const ref = Night.read(reference);
    ref.station = state.station;
    const poem = Night.poems[state.station], get = id => document.getElementById(id);
    get("pairMeta").textContent = "武汉末班车　／　" + poem.time + "　" + poem.place;
    get("pairPoem").textContent = poem.title;
    get("leftTitle").textContent = "对页 · " + name;
    let changed = 0, total = 0;
    const rows = poem.lines.map((parts, i) => {
      const row = node("div", "", "pairrow");
      const left = node("p"), right = node("p");
      for (const [line,label] of [[left,"对页"],[right,"本稿"]]) {
        line.append(node("small",label,"mobile-tag"));
      }
      for (const [j,part] of parts.entries()) {
        if (typeof part === "string") { left.append(part); right.append(part); continue; }
        const a = Night.trace(ref,i,j), b = Night.trace(state,i,j);
        total++;
        if (a.word === b.word) {
          const word = node("span",a.word);
          word.tabIndex = -1; word.dataset.wordId = i+"-"+j;
          left.append(word); right.append(b.word);
          continue;
        }
        changed++;
        const word = button(a.word, "take-"+i+"-"+j, "取第"+(i+1)+"行的「"+a.word+"」入本稿", () => take(i,j,a));
        word.className = "takeword"; word.dataset.wordId = i+"-"+j;
        left.append(word); right.append(node("em",b.word,"diffword"));
      }
      row.append(left, right);
      return row;
    });
    get("pairLines").replaceChildren(...rows);
    get("pairNote").textContent = "本站三册共用的 "+total+" 处词位中，"+changed+" 处读法不同。";
    const codes = [["对页 · "+name,reference.events],["本稿",events]].map(([title,score]) => {
      const col = node("div");
      col.append(node("strong",title), node("code",PaperScore.encode(score)));
      return col;
    });
    get("pairCodes").replaceChildren(node("p","两份还原码各存一套三站谱。分别按码打开，选本笺所印站名对读。"),...codes);
  }
};
