import {
  actions,
  forecast,
  FLOOR_NAMES,
  grade,
  replay,
  tally,
  ticketState,
} from "./engine.mjs";
import { drawRoom } from "./rooms.mjs";

const $ = (selector) => document.querySelector(selector);
const STORE = "begonia-theatre.dispatch.v1";
const pad = (n) => String(n).padStart(2, "0");
const label = {
  future: "预约",
  waiting: "候梯",
  aboard: "车内",
  punctual: "准时",
  late: "迟到",
  missed: "已离站",
  stranded: "滞留",
};
const shifts = await fetch("./shifts.json")
  .then((r) => {
    if (!r.ok) throw new Error("读取班表失败");
    return r.json();
  })
  .catch(() => {
    $("#notice").hidden = false;
    $("#notice").textContent = "读取班表失败，请从本地 HTTP 服务打开并刷新。";
    return [];
  });

if (shifts.length) start();

function start() {
  const save = {
    version: 1,
    current: 0,
    routes: shifts.map(() => []),
    best: shifts.map(() => null),
  };
  const notice = (message) => {
    $("#notice").hidden = false;
    $("#notice").textContent = message;
  };
  try {
    const raw = localStorage.getItem(STORE);
    if (raw) {
      const data = JSON.parse(raw);
      if (
        data.version !== 1 ||
        !Array.isArray(data.routes) ||
        !Array.isArray(data.best) ||
        !Number.isInteger(data.current) ||
        !shifts[data.current]
      )
        throw new Error();
      save.current = data.current;
      shifts.forEach((s, i) => {
        try {
          replay(s, data.routes[i]);
          save.routes[i] = data.routes[i];
        } catch {
          notice("部分班次存档无法读取，已为该班次重新开班。");
        }
        if (data.best[i] != null) {
          try {
            if (!tally(s, replay(s, data.best[i]).at(-1)).over)
              throw new Error();
            save.best[i] = data.best[i];
          } catch {
            notice("一份历史成绩无法读取，已保留可用的班表。");
          }
        }
      });
    }
  } catch {
    notice("存档不可用，已开启新班次。");
  }
  const persist = () => {
    try {
      localStorage.setItem(STORE, JSON.stringify(save));
    } catch {
      notice("浏览器无法保存。当前班次可继续游玩。");
    }
  };
  const shift = () => shifts[save.current];
  const route = () => save.routes[save.current];
  let frames, state, options;
  const tower = $("#tower");
  for (let f = 4; f >= 1; f--) {
    const row = document.createElement("div");
    row.id = "floor-" + f;
    row.className = "floor";
    row.innerHTML =
      '<div class="floor-label"><span class="floor-number">' +
      pad(f) +
      "F</span>" +
      FLOOR_NAMES[f] +
      '</div><div class="scene"><canvas aria-hidden="true"></canvas><span class="waiting-sign" hidden></span></div><div class="shaft"></div>';
    tower.append(row);
    drawRoom(row.querySelector("canvas"), f);
  }
  function render() {
    const s = shift();
    frames = replay(s, route());
    state = frames.at(-1);
    options = actions(s, state);
    const result = tally(s, state);
    $("#opening").textContent = s.opening;
    $("#clock").textContent = s.clock;
    $("#actno").textContent = "ACT " + pad(save.current + 1);
    $("#shiftname").textContent = s.title;
    $("#time").innerHTML =
      pad(state.minute) + " <em>/ " + pad(s.limit) + "</em>";
    $("#score").textContent = String(result.score).padStart(3, "0");
    $("#served").innerHTML =
      result.punctual + result.late + " <em>/ " + s.people.length + "</em>";
    const onboard = state.tickets.filter(
      (t) => t.boarded !== null && t.arrived === null,
    ).length;
    $("#carinfo").innerHTML =
      "<span>第 <b>" +
      pad(state.minute) +
      "</b> 分</span><span>轿厢 <b>" +
      state.floor +
      "F</b></span><span>载客 <b>" +
      onboard +
      "/2</b></span>";
    for (let f = 1; f <= 4; f++) {
      const row = $("#floor-" + f),
        at = state.floor === f,
        shaft = row.querySelector(".shaft");
      row.classList.toggle("current", at);
      const waiting = s.people.filter(
        (p, i) => p.from === f && ticketState(s, state, i) === "waiting",
      );
      const sign = row.querySelector(".waiting-sign");
      sign.hidden = !waiting.length;
      sign.textContent = waiting.length + " 人候梯";
      if (at && !shaft.firstChild)
        shaft.innerHTML =
          '<div class="cab" aria-hidden="true"><i><b>◆</b></i></div>';
      if (!at) shaft.replaceChildren();
    }
    const boardOptions = options.filter((x) => x.startsWith("board-"));
    const boards = $("#board-options");
    boards.replaceChildren();
    if (!boardOptions.length) {
      const button = document.createElement("button");
      button.disabled = true;
      button.textContent = result.over
        ? "本班已收车"
        : onboard === 2
          ? "已满载 · 请前往乘客目的层"
          : "本层暂无可接乘客";
      boards.append(button);
    }
    boardOptions.forEach((action) => {
      const p = s.people.find((p) => "board-" + p.id === action),
        button = document.createElement("button");
      button.dataset.act = action;
      button.textContent = "接 " + p.name + " → " + p.to + "F";
      boards.append(button);
    });
    const buttons = document.querySelectorAll(".controls [data-act]");
    for (const button of buttons) {
      const action = button.dataset.act;
      const title =
        { up: "↑ 上行一层", down: "↓ 下行一层", wait: "· 等一分钟" }[action] ||
        button.textContent;
      button.disabled = !options.includes(action);
      button.textContent = title;
      if (button.disabled) continue;
      const hint = forecast(s, state, action),
        sub = document.createElement("small");
      sub.textContent = hint.detail;
      button.append(sub);
      button.title = "执行至第 " + pad(hint.minute) + " 分 · " + hint.detail;
    }
    $("#feedback").textContent = state.minute
      ? state.last
      : "每次接人或移动耗时 1 分钟，到站自动下客。";
    $("#tickets").innerHTML = s.people
      .map((p, i) => {
        const status = ticketState(s, state, i),
          t = state.tickets[i];
        let text = label[status],
          urgent = false;
        let info =
          "第 " +
          pad(p.release) +
          " 分到场 · 最晚 " +
          pad(p.close) +
          " 分接妥 · 乘梯 ≤ " +
          p.ride +
          " 分";
        if (status === "waiting") {
          text = "候梯 · 余 " + (p.close - state.minute) + " 分";
          urgent = p.close - state.minute === 1;
        }
        if (status === "future") text = "第 " + pad(p.release) + " 分到场";
        if (status === "aboard" || status === "stranded") {
          const due = t.boarded + p.ride;
          urgent = state.minute >= due;
          text =
            status === "stranded"
              ? "收班滞留"
              : due < state.minute
                ? "车内 · 已延误"
                : "车内 → " + p.to + "F";
          info =
            "第 " +
            pad(t.boarded) +
            " 分上车 · 最晚 " +
            pad(due) +
            " 分抵达 " +
            p.to +
            "F";
        }
        if (status === "punctual" || status === "late")
          info =
            "第 " +
            pad(t.boarded) +
            " 分上车 · 第 " +
            pad(t.arrived) +
            " 分送达 · " +
            (status === "punctual" ? "+100" : "+40") +
            " 分";
        return (
          '<li><div class="passline"><b>' +
          p.name +
          '</b><span class="route">' +
          p.from +
          "F → " +
          p.to +
          'F</span><span class="tag ' +
          status +
          (urgent ? " urgent" : "") +
          '">' +
          text +
          '</span></div><p class="passinfo">' +
          info +
          "</p></li>"
        );
      })
      .join("");
    $("#ending").hidden = !result.over;
    if (result.over) {
      $("#grade").textContent = grade(s, state);
      $("#enddetail").textContent =
        result.punctual +
        " 人准时，" +
        result.late +
        " 人迟到，" +
        (result.missed + result.stranded) +
        " 人未送达。";
      $("#next").textContent =
        save.current === shifts.length - 1 ? "回到班次册" : "进入下一幕";
    }
    $("#restart").disabled = !route().length;
    $("#history").disabled = !route().length && !save.best[save.current];
  }
  function recordFinish() {
    const s = shift(),
      total = tally(s, state),
      best = save.best[save.current];
    if (!total.over) return;
    const high = best ? tally(s, replay(s, best).at(-1)).score : -1;
    if (
      total.score > high ||
      (high === total.score && route().length < best.length)
    )
      save.best[save.current] = route().slice();
  }
  function act(action) {
    if (!options.includes(action)) return;
    route().push(action);
    render();
    recordFinish();
    persist();
    if (tally(shift(), state).over) $("#next").focus({ preventScroll: true });
  }
  document.querySelector(".controls").addEventListener("click", (e) => {
    const button = e.target.closest("[data-act]");
    if (button) act(button.dataset.act);
  });
  const modal = $("#modal"),
    body = $("#modal-body");
  modal.setAttribute("aria-labelledby", "modal-title");
  function show(title, html) {
    $("#modal-title").textContent = title;
    body.innerHTML = html;
    if (!modal.open) modal.showModal();
    $("#close").focus();
  }
  $("#close").onclick = () => modal.close();
  modal.addEventListener("click", (e) => {
    if (e.target === modal) {
      const b = modal.getBoundingClientRect();
      if (
        e.clientX < b.left ||
        e.clientX > b.right ||
        e.clientY < b.top ||
        e.clientY > b.bottom
      )
        modal.close();
    }
  });
  function select(i) {
    save.current = i;
    persist();
    render();
    if (modal.open) modal.close();
    window.scrollTo(0, 0);
  }
  function book() {
    show(
      "班次册",
      shifts
        .map((s, i) => {
          const path = save.routes[i],
            r = tally(s, replay(s, path).at(-1)),
            best = save.best[i];
          const record = best
            ? "最高 " + tally(s, replay(s, best).at(-1)).score + " 分"
            : "尚无结算";
          const now = r.over
            ? "已收车"
            : path.length
              ? "继续 · 第 " + path.length + " 分"
              : "开班";
          return (
            '<button class="book-row" data-shift="' +
            i +
            '"><div><b>' +
            pad(i + 1) +
            "　" +
            s.title +
            "</b><small>" +
            s.clock +
            " · " +
            s.people.length +
            " 位乘客 · " +
            s.limit +
            " 分钟</small></div><span>" +
            now +
            "<br>" +
            record +
            "</span></button>"
          );
        })
        .join(""),
    );
    body
      .querySelectorAll("[data-shift]")
      .forEach((b) => (b.onclick = () => select(Number(b.dataset.shift))));
  }
  $("#shifts").onclick = book;
  $("#help").onclick = () =>
    show(
      "乘务手册",
      "<p>在关班前，把乘客送到合约上的目的层。每次上行、下行、等候或接一人，都消耗 1 分钟。车有两个席位，抵达目的层自动下客。</p><p>接客完成时可以恰好等于接客截止。乘梯时限从上车完成后算，到期当分钟下车仍算准时。迟到乘客一直占座，到站计 40 分；准时计 100 分。未送达计 0 分。</p><p>按钮会预告下客、离站及这一步必然造成的失约。此提示按直达所需的最短时间计算。时钟只在操作后前进。所有预约从开班起公开。班次册可随时切换，每一幕的当前路线会自动保存。</p><p>键盘 <kbd>↑</kbd> <kbd>↓</kbd> 移动，<kbd>.</kbd> 等候，<kbd>1</kbd> 或 <kbd>2</kbd> 接当前操作栏对应的乘客。<kbd>Esc</kbd> 关闭窗口。</p>",
    );
  $("#restart").onclick = () => {
    show(
      "重新排班",
      '<p>从本幕第 00 分重新开始，已结算的最高分会保存在班次册。</p><div class="actions"><button id="cancel">继续当前班次</button><button class="primary" id="confirm">确认重排</button></div>',
    );
    $("#cancel").onclick = () => modal.close();
    $("#confirm").onclick = () => {
      save.routes[save.current] = [];
      select(save.current);
    };
  };
  $("#next").onclick = () =>
    save.current < shifts.length - 1 ? select(save.current + 1) : book();
  $("#history").onclick = () => {
    const s = shift(),
      best = save.best[save.current];
    let source = route();
    show(
      "调度记录",
      "<p>拖动分钟刻度检查当时的乘客和车厢。可以从选中的时刻重新排后半程。</p>" +
        (best ? '<button id="switch-record">查看最高分路线</button>' : "") +
        '<div class="review-bar"><label for="cursor">分钟</label><input id="cursor" type="range" min="0"><output id="position" for="cursor"></output></div><div class="review-card" id="snapshot"></div><button class="primary" id="branch">从此刻继续</button><ol class="log" id="log"></ol>',
    );
    const cursor = $("#cursor");
    function selectRecord() {
      const all = replay(s, source);
      cursor.max = all.length - 1;
      cursor.value = all.length - 1;
      $("#log").innerHTML = all
        .slice(1)
        .map(
          (f) =>
            '<li><span class="minute">' +
            pad(f.minute) +
            "</span><span>" +
            f.last +
            "</span></li>",
        )
        .join("");
      const update = () => {
        const f = all[Number(cursor.value)],
          result = tally(s, f);
        const riders = s.people
          .filter(
            (p, i) =>
              f.tickets[i].boarded !== null && f.tickets[i].arrived === null,
          )
          .map((p) => p.name);
        $("#position").textContent =
          pad(f.minute) + " / " + pad(all.length - 1);
        $("#snapshot").innerHTML =
          "<b>" +
          f.floor +
          "F " +
          FLOOR_NAMES[f.floor] +
          "</b> · " +
          result.score +
          " 分<br>车内：" +
          (riders.join("、") || "空车") +
          "<br>" +
          f.last;
        $("#branch").disabled =
          result.over || (source === route() && f.minute === route().length);
      };
      cursor.oninput = update;
      update();
    }
    if (best)
      $("#switch-record").onclick = (e) => {
        source = source === best ? route() : best;
        e.currentTarget.textContent =
          source === best ? "查看当前路线" : "查看最高分路线";
        selectRecord();
      };
    $("#branch").onclick = () => {
      save.routes[save.current] = source.slice(0, Number(cursor.value));
      select(save.current);
    };
    selectRecord();
  };
  document.addEventListener("keydown", (e) => {
    if (
      modal.open ||
      e.repeat ||
      e.ctrlKey ||
      e.altKey ||
      e.metaKey ||
      e.shiftKey
    )
      return;
    const boards = options.filter((a) => a.startsWith("board-"));
    const action = {
      ArrowUp: "up",
      ArrowDown: "down",
      ".": "wait",
      1: boards[0],
      2: boards[1],
    }[e.key];
    if (action) {
      e.preventDefault();
      act(action);
    }
  });
  render();
}
