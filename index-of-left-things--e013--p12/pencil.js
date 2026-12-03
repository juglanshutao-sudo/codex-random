"use strict";
const field = document.getElementById("pencil");
const note = document.querySelector(".paper-note");
const statusLine = document.getElementById("save-state");
const printButton = document.getElementById("print-one");
const key = "luwan:slip:" + field.dataset.key;
try {
  field.value = localStorage.getItem(key) || "";
  statusLine.textContent = "可写 120 字，批注保存在本浏览器。";
} catch {
  statusLine.textContent = "可写 120 字，批注随本页打印。";
}
function updatePaper() {
  note.textContent = field.value.trim().replace(/\s+/gu, " ");
}
field.addEventListener("input", () => {
  updatePaper();
  try {
    if (field.value) localStorage.setItem(key, field.value);
    else localStorage.removeItem(key);
    statusLine.textContent = field.value ? "批注已留在本浏览器。" : "批注已清空。";
  } catch {
    statusLine.textContent = "当前浏览器无法保存，此次批注可随页打印。";
  }
});
updatePaper();
field.hidden = false;
printButton.hidden = false;
printButton.addEventListener("click", () => window.print());
