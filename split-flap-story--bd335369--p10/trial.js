const midway = score.stops.slice(1,-1);
midway.forEach((s,i) => $("#trialphrase").add(new Option(s.word+" · "+s.gloss,i+1)));
story.rings.forEach((_,i) => $("#trialwheel").add(new Option("第 "+(i+1)+" 列",i)));
let beat = midway[0].first - score.stops[0].last;
function renderTrial() {
  const leg = Number($("#trialphrase").value), wheel = Number($("#trialwheel").value);
  const stop = score.stops[leg], before = score.stops[leg-1], deadline = stop.last-before.last;
  $("#delay").max = deadline;
  const lag = Number($("#delay").value), trial = runDelayTrial(story,score,leg,wheel,lag);
  beat = Math.min(Math.max(0,beat),deadline);
  const original = stop.last-stop.first+1;
  $("#delayvalue").textContent = lag+" 拍";
  $("#delay").setAttribute("aria-valuetext",lag+" 拍");
  const table = $("#timetable");
  table.replaceChildren();
  const header = table.createTHead().insertRow();
  function heading(row,text,scope) {
    const cell = document.createElement("th");
    cell.scope = scope;
    cell.textContent = text;
    row.append(cell);
    return cell;
  }
  heading(header,"拍","col");
  trial.frames.forEach((_,t) => {
    const c = heading(header,t,"col");
    if (t===beat) c.className="beatmark";
  });
  const body = table.createTBody();
  story.rings.forEach((_,i) => {
    const row = body.insertRow();
    const label = heading(row,"轮 "+(i+1),"row");
    if (wheel===i) label.className="wheelmark";
    trial.frames.forEach((f,t) => {
      const c = row.insertCell();
      c.textContent = f.word[i].trim() || "␣";
      if (f.matches) c.classList.add("together");
      if (t===beat) c.classList.add("atbeat");
    });
  });
  $("#backbeat").disabled = beat===0;
  $("#forwardbeat").disabled = beat===deadline;
  $("#beatno").textContent = "第 "+beat+" 拍 / "+deadline;
  $("#trialword").textContent = trial.frames[beat].word;
  $("#trialword").setAttribute("aria-label",trial.frames[beat].word);
  $("#trialcount").textContent = trial.count+" 拍 / "+(story.tickMs*trial.count/1000).toFixed(2)+" 秒";
  const wait = stop.travel[wheel]===0 ? "这一列已经在目标齿位，无需启动。" : "第 "+(wheel+1)+" 列要向前走 "+stop.travel[wheel]+" 齿。";
  const windowText = trial.count ? "第 "+trial.first+" 至 "+deadline+" 拍六轮齐字。" : "到第 "+deadline+" 拍仍未拼齐，这行留言错过了发报时限。";
  $("#trialnote").textContent = wait+" "+windowText+" 原谱可读 "+original+" 拍。";
}
$("#trialphrase").addEventListener("change", () => {
  const leg = Number($("#trialphrase").value);
  beat = score.stops[leg].first-score.stops[leg-1].last;
  renderTrial();
});
$("#trialwheel").addEventListener("change",renderTrial);
$("#delay").addEventListener("input",renderTrial);
$("#backbeat").addEventListener("click",()=>{beat--;renderTrial();});
$("#forwardbeat").addEventListener("click",()=>{beat++;renderTrial();});
renderTrial();
