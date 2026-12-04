(() => {
  "use strict";
  const element = id => document.getElementById(id);
  const timing = window.blindTiming;
  const rate = 48000;
  if (!timing?.length) {
    element("status").textContent = "无法载入段落表，请检查文件";
    return;
  }

  const params = new URLSearchParams(location.search);
  const requested = Number(params.get("cue") || 1);
  let index = Number.isInteger(requested) && requested >= 1 && requested <= timing.length ? requested - 1 : 0;
  const reverse = params.get("order") === "ba";
  const sources = {A: reverse ? "two" : "one", B: reverse ? "one" : "two", Dry: "dry"};
  const session = Array.from(crypto.getRandomValues(new Uint8Array(12)), n => n.toString(16).padStart(2, "0")).join("");
  const records = timing.map(row => ({cue: row.number, A: "", B: "", common: "", revealed: false, post_reveal_note: ""}));
  const completed = timing.map(() => new Set());
  const fields = {noteA: "A", noteB: "B", noteSame: "common"};
  const buttons = Object.keys(sources);
  const seconds = value => value.toFixed(1) + " 秒";
  let lockedAt = null;
  let firstReveal = null;
  let keyRequest = null;
  let pendingReveal = null;

  function notes(record) {
    return {A: record.A, B: record.B, common: record.common};
  }

  function progress(t) {
    const duration = timing[index].frames / rate;
    element("time").textContent = seconds(t) + " / " + seconds(duration);
    element("bar").style.width = 100 * Math.min(1, t / duration) + "%";
  }

  function markButton(activeTrack) {
    for (const track of buttons) element("play" + track).setAttribute("aria-pressed", String(track === activeTrack));
  }

  const audio = new BlindPlayback({
    onState(state, track) {
      const name = track === "Dry" ? "原声" : track;
      const messages = {
        loading: "载入中", playing: "播放中 · " + name,
        ended: name + " 已播完，可原位重听", failed: "未能播放 " + name + "，可再次点击重试"
      };
      markButton(state === "loading" || state === "playing" ? track : null);
      element("status").textContent = messages[state];
    },
    onProgress: progress,
    onComplete(cue, track) {
      completed[cue - 1].add(track);
      if (cue === index + 1) refreshGate();
    }
  });

  function stop(message) {
    audio.stop();
    markButton(null);
    progress(0);
    element("status").textContent = message;
  }

  function eligible() {
    return completed[index].has("A") && completed[index].has("B");
  }

  function refreshGate() {
    const revealed = records[index].revealed;
    element("reveal").disabled = revealed || !eligible() || pendingReveal !== null;
    element("reveal").textContent = revealed ? "本段已揭晓" : "核对本段原声与演出谱";
    element("revealHint").textContent = revealed ? "可重听本段及共享原声。" :
      eligible() ? (lockedAt ? "本次原话已锁定，可揭晓本段。" : "可继续盲听其他段落，或结束盲听以核对本段。") :
      "听完本段的 A 和 B 可核对原声。";
  }

  function show() {
    const record = records[index];
    element("windowTitle").textContent = "第 " + (index + 1) + " 段";
    for (const [id, key] of Object.entries(fields)) {
      element(id).value = record[key];
      element(id).readOnly = lockedAt !== null;
    }
    element("notesHint").textContent = lockedAt ? "全部六段的首次原话已锁定。补记可另行填写。" : "可按自己的话填写，也可以留空。";
    element("postField").hidden = lockedAt === null;
    element("postNote").value = record.post_reveal_note;
    Array.from(element("windows").children).forEach((b, i) => b.setAttribute("aria-pressed", String(i === index)));
    element("confirmation").hidden = true;
    element("returnLink").hidden = firstReveal === null;
    element("answer").hidden = !record.revealed;
    element("playDry").hidden = !record.revealed;
    element("answer").replaceChildren();
    if (record.revealed) {
      const row = window.blindWindows[index];
      const lines = ["A · " + row.key[reverse ? 1 : 0], "B · " + row.key[reverse ? 0 : 1],
        "共同手势 · " + row.hand + "。原声在 " + seconds(row.anchor_offset / rate) + " 进入。"];
      for (const line of lines) {
        const paragraph = document.createElement("p");
        paragraph.textContent = line;
        element("answer").append(paragraph);
      }
    }
    refreshGate();
  }

  function loadKey() {
    if (window.blindWindows) return Promise.resolve();
    if (!keyRequest) {
      keyRequest = new Promise((resolve, reject) => {
        const script = document.createElement("script");
        script.onload = () => window.blindWindows ? resolve() : reject(new Error("missing key"));
        script.onerror = () => { script.remove(); reject(new Error("key unavailable")); };
        script.src = "blind-data.js";
        document.head.append(script);
      }).catch(error => { keyRequest = null; throw error; });
    }
    return keyRequest;
  }

  async function reveal() {
    if (!eligible() || pendingReveal !== null || records[index].revealed) return;
    const target = index;
    if (!lockedAt) {
      if (element("confirmation").hidden) return;
      lockedAt = new Date().toISOString();
      for (const row of records) row.before_any_reveal = Object.freeze(notes(row));
    }
    stop("正在读取本段演出谱");
    pendingReveal = target;
    show();
    try {
      await loadKey();
      if (index !== target) return;
      const record = records[target];
      if (!firstReveal) firstReveal = {cue: target + 1, at: new Date().toISOString()};
      record.pre_reveal = {...record.before_any_reveal};
      record.revealed = true;
      element("status").textContent = "本段已揭晓";
    } catch {
      if (index === target) element("status").textContent = "演出谱未能载入。原话已锁定，可再次点击核对。";
    } finally {
      pendingReveal = null;
      show();
    }
  }

  for (const [id, key] of Object.entries(fields)) element(id).oninput = () => {
    if (!lockedAt) records[index][key] = element(id).value;
  };
  element("postNote").oninput = () => {
    if (lockedAt) records[index].post_reveal_note = element("postNote").value;
  };
  for (const track of buttons) element("play" + track).onclick = () => {
    if (track === "Dry" && !records[index].revealed) return;
    const row = timing[index];
    const source = "audio/windows/" + String(index + 1).padStart(2, "0") + "/" + sources[track] + ".flac";
    audio.play({cue: index + 1, track, source, after_reveal: records[index].revealed,
      after_any_reveal: firstReveal !== null}, row.frames / rate);
  };
  element("stop").onclick = () => stop("已停止");
  timing.forEach((row, i) => {
    const button = document.createElement("button");
    button.type = "button";
    button.textContent = String(i + 1).padStart(2, "0");
    button.setAttribute("aria-label", "第 " + (i + 1) + " 段");
    button.onclick = () => { stop("准备就绪"); index = i; progress(0); show(); };
    element("windows").append(button);
  });
  element("reveal").onclick = () => {
    if (!eligible()) return;
    if (lockedAt) { reveal(); return; }
    element("confirmation").hidden = false;
    element("cancelReveal").focus();
  };
  element("cancelReveal").onclick = () => {
    element("confirmation").hidden = true;
    element("reveal").focus();
  };
  element("confirmReveal").onclick = reveal;
  element("save").onclick = () => {
    const playback = audio.snapshot().map(entry => {
      const row = timing[entry.cue - 1];
      return {...entry, source_sha256: row.source_sha256[sources[entry.track]],
        start_frame: row.start_frame, frames: row.frames, anchor_offset: row.anchor_offset};
    });
    const data = {schema: 2, session, order: reverse ? "ba" : "ab", sample_rate: rate,
      locked_at: lockedAt, first_reveal: firstReveal, playback,
      records: records.map(record => ({...record, plays: playback.filter(event => event.cue === record.cue)}))};
    const url = URL.createObjectURL(new Blob([JSON.stringify(data, null, 2)], {type: "application/json"}));
    const link = document.createElement("a");
    link.href = url;
    link.download = "听记-" + session + ".json";
    link.click();
    setTimeout(() => URL.revokeObjectURL(url), 5000);
  };
  stop("准备就绪");
  show();
})();
