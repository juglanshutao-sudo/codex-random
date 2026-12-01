"use strict";
const book = window.MIRROR_BOOK;
const element = (id) => document.getElementById(id);
const toc = element("toc");
let current = 0;
let side = 0;
let sourceRow = null;

function number(n) { return String(n).padStart(2, "0"); }
function textOf(line) { return line.tokens.map((t) => t.text).join("") + line.end; }

function showNote() {
  const poem = book[current];
  const note = element("comparison");
  note.replaceChildren();
  const label = document.createElement("b");
  const desc = document.createElement("span");
  if (sourceRow === null) {
    note.hidden = true;
    return;
  } else {
    note.hidden = false;
    const other = poem.readings[1 - side];
    const pos = other.findIndex((row) => row.row === sourceRow);
    label.textContent = (side ? "顺" : "反") + "读 · 第 " + (pos + 1) + " 行";
    desc.className = "paired";
    desc.textContent = textOf(other[pos]);
  }
  const jump = document.createElement("button");
  jump.className = "jump";
  jump.textContent = "翻到此句 ↗";
  jump.addEventListener("click", () => {
    side = 1 - side;
    render();
    const selected = element("verses").querySelector('[aria-pressed="true"]');
    selected.focus();
  });
  note.append(label, desc, jump);
}

function chooseLine(id) {
  sourceRow = sourceRow === id ? null : id;
  for (const button of element("verses").children) {
    button.setAttribute("aria-pressed", Number(button.dataset.row) === sourceRow);
  }
  showNote();
}

function render() {
  const poem = book[current];
  document.title = poem.title + " · 镜句小谱";
  for (const [i, button] of [...toc.children].entries()) button.setAttribute("aria-current", i === current);
  element("title").textContent = poem.title;
  element("folio").textContent = "第 " + (current === 0 ? "一" : current === 1 ? "二" : current+1) + " 折　／　" + poem.form;
  element("formLabel").textContent = poem.form === "行镜" ? "一行一格 · 行序反转" : "一行三格 · 词序反转";
  element("plate").src = "assets/" + poem.art + ".webp";
  element("plate").alt = poem.art === "letter" ? "木刻插图：两颗锈钉下的蓝门牌，压着一封盖了返程戳的信。" : "木刻插图：针穿过一方布，朱红棉线在布边绕了一个圈。";
  element("voice").textContent = poem.voices[side];
  element("folioNumber").textContent = "读本 " + number(current * 2 + side + 1) + " / " + number(book.length * 2);
  element("front").setAttribute("aria-pressed",side===0);
  element("back").setAttribute("aria-pressed",side===1);
  const list = element("verses");
  list.replaceChildren();
  for (const [i, line] of poem.readings[side].entries()) {
    const button = document.createElement("button");
    button.className = "verse";
    button.dataset.row = line.row;
    button.setAttribute("aria-pressed", sourceRow === line.row);
    button.setAttribute("aria-label", "第" + (i+1) + "行，" + textOf(line) + "，查看镜句");
    const num = document.createElement("span");
    num.className = "num"; num.textContent = number(i + 1);
    const words = document.createElement("span");
    words.className = "words"; words.textContent = textOf(line);
    button.append(num, words);
    button.addEventListener("click", () => chooseLine(line.row));
    button.addEventListener("keydown",(event) => {
      const targets = {ArrowDown:Math.min(i+1,list.children.length-1), ArrowUp:Math.max(0,i-1), Home:0, End:list.children.length-1};
      if (Object.hasOwn(targets,event.key)) {
        event.preventDefault(); list.children[targets[event.key]].focus();
      }
    });
    list.append(button);
  }
  showNote();
}

for (const [i, poem] of book.entries()) {
  const button = document.createElement("button");
  const num = document.createElement("small"); num.textContent = number(i+1);
  button.append(num, document.createTextNode(poem.title));
  button.addEventListener("click", () => { current=i; side=0; sourceRow=null; render(); });
  toc.append(button);
}
element("front").addEventListener("click", () => {side=0; render();});
element("back").addEventListener("click", () => {side=1; render();});
element("help").addEventListener("click", () => element("guide").showModal());
element("close").addEventListener("click", () => element("guide").close());
render();

// Each clickable cell has an immutable manuscript address. The identical
// words on either side of a palindrome stay independently traceable.
function selectCell(id) {
  const locations = [];
  for (const button of element("fold-columns").querySelectorAll(".cell")) {
    const match = button.dataset.id === id;
    button.setAttribute("aria-pressed", match);
    if (match) locations.push(button.dataset.location);
  }
  const [row, column] = id.split(".");
  sourceRow = Number(row);
  element("fold-location").textContent = "原稿 " + row + " 行 " + column + " 格　·　" + locations.join("　↔　");
}

function openFoldout() {
  const poem = book[current];
  const columns = element("fold-columns");
  element("fold-title").textContent = poem.title;
  element("fold-annotation").textContent = poem.margin;
  element("fold-notes").open = false;
  columns.replaceChildren();
  columns.style.setProperty("--fold-rows", poem.readings[0].length + 1);
  for (const [direction, reading] of poem.readings.entries()) {
    const col = document.createElement("section");
    col.className = "fold-col";
    const heading = document.createElement("h3");
    const label = document.createElement("small");
    const name = direction ? "反读" : "顺读";
    label.textContent = name;
    heading.append(label, document.createTextNode(poem.voices[direction]));
    col.append(heading);
    for (const [i, line] of reading.entries()) {
      const row = document.createElement("div"); row.className = "fold-line";
      const index = document.createElement("span"); index.className = "folio-id"; index.textContent = number(i + 1);
      const cells = document.createElement("span"); cells.className = "cells";
      for (const [j, token] of line.tokens.entries()) {
        const cell = document.createElement("button");
        cell.className = "cell";
        if (j === line.tokens.length - 1 && line.end) {
          const chars = Array.from(token.text);
          const ending = document.createElement("span");
          ending.className = "keep-end";
          ending.textContent = chars.pop() + line.end;
          cell.append(document.createTextNode(chars.join("")), ending);
        } else {
          cell.textContent = token.text;
        }
        cell.dataset.id = token.id;
        cell.dataset.location = name + " " + (i + 1) + " 行 " + (j + 1) + " 格";
        cell.setAttribute("aria-label",cell.dataset.location + "：" + token.text);
        cell.addEventListener("click", () => selectCell(token.id));
        cells.append(cell);
      }
      row.append(index, cells);
      col.append(row);
    }
    columns.append(col);
  }
  const initial = sourceRow ?? (poem.hinge + 1);
  const row = poem.readings[side].find((line) => line.row === initial);
  selectCell(row.tokens[0].id);
  element("foldout").showModal();
}

element("spread-open").addEventListener("click",openFoldout);
element("fold-close").addEventListener("click", () => element("foldout").close());
element("foldout").addEventListener("close",render);
