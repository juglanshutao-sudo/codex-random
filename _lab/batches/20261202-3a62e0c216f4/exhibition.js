const entries = Array.from(document.querySelectorAll(".entry"));
const category = document.querySelector("#category");
const query = document.querySelector("#query");
const count = document.querySelector("#count");
const empty = document.querySelector("#no-match");

function filterEntries() {
  const needle = query.value.toLocaleLowerCase().trim();
  let matches = 0;
  for (const entry of entries) {
    const categoryMatches = !category.value || entry.dataset.category === category.value;
    const textMatches = !needle || entry.textContent.toLocaleLowerCase().includes(needle);
    entry.hidden = !(categoryMatches && textMatches);
    if (!entry.hidden) matches++;
  }
  count.textContent = "显示 " + matches + " / " + entries.length + " 项";
  empty.hidden = matches !== 0;
}

category.addEventListener("change", filterEntries);
query.addEventListener("input", filterEntries);
document.querySelector("#filters").hidden = false;
filterEntries();
