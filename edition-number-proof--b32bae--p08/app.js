"use strict";
const $ = id => document.getElementById(id);
const esc = value => String(value ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
let batch, selected, filter = "all";
const stateName = row => row.issues.length ? "待复核" : "相符";
const shortStatus = row => {
  const codes = row.issues.map(i => i.code);
  if (codes.includes("other_sku")) return "版次错配";
  if (codes.includes("duplicate_registration") || codes.includes("ambiguous_owner")) return "归属有歧义";
  if (codes.includes("checksum")) return "校验位错误";
  if (codes.includes("missing")) return "资料缺失";
  if (codes.some(c => c.endsWith("_unconfirmed"))) return "号段待核";
  return stateName(row);
};
function setup(snapshot, rows, files, isDemo, baseline=null, revision=null) {
  batch = {snapshot, rows, files, isDemo, baseline:baseline || {rows,file:files.csv},revision};
  $("handoff").hidden = !revision;
  $("handoff").innerHTML = revision ? '<div class="ledger-heading"><h2>改稿交接</h2><span>按初校 SKU 对读</span></div><p>'+
    reviewSummary(revision)+'</p><details class="trace"><summary>逐版改动与未交回记录</summary>'+reviewLedger(revision)+'</details>' : "";
  selected = rows[0].sku;
  filter = "all";
  $("search").value = "";
  $("dataset").textContent = isDemo ? "教学样本 / 自制号段" : files.csv.name;
  $("serial").textContent = snapshot.serial; $("date").textContent = snapshot.date;
  const count = rows.filter(r => r.issues.length).length;
  $("summary").textContent = rows.length + " 个版次　/　" + count + " 个待复核　/　" + (rows.length-count) + " 个相符";
  if (revision) $("summary").textContent = rows.length+" 个交回版次　/　"+count+" 个号码待复核　/　"+(rows.length-count)+" 个号码相符";
  $("total").textContent = rows.length + " SKU";
  renderList();
}
function visible() {
  const query = $("search").value.trim().toLowerCase();
  return batch.rows.filter(r => (filter === "all" || (filter === "bad") === !!r.issues.length) &&
    [r.sku,r.title,r.binding].some(v => v.toLowerCase().includes(query)));
}
function renderList() {
  const rows = visible();
  if (!rows.some(r => r.sku === selected)) selected = rows[0]?.sku;
  $("filters").innerHTML = [["all","全部"],["bad","待复核"],["ok","相符"]].map(([k,v]) =>
    '<button data-filter="'+k+'" aria-pressed="'+(filter === k)+'">'+v+'</button>').join("");
  $("rows").innerHTML = rows.map(r => '<button class="edition '+(r.issues.length ? "bad" : "")+'" data-sku="'+esc(r.sku)+'" aria-current="'+(selected === r.sku)+'"><i class="spine" aria-hidden="true"></i><span><strong>'+esc(r.title)+'</strong><small>'+esc(r.sku)+' · '+esc(r.binding)+'</small></span><em>'+stateName(r)+'</em></button>').join("");
  const index = rows.findIndex(r => r.sku === selected);
  $("position").textContent = rows.length ? "第 " + (index + 1) + " / " + rows.length + " 个版次" : "0 个版次";
  $("prev-edition").disabled = index < 1;
  $("next-edition").disabled = index < 0 || index === rows.length - 1;
  $("empty").hidden = !!rows.length;
  renderDetail(rows.find(r => r.sku === selected));
}

// EAN-13 parity encodings. Rendered from the text, never sampled from a cover image.
const lCode = ["0001101","0011001","0010011","0111101","0100011","0110001","0101111","0111011","0110111","0001011"];
const parity = ["LLLLLL","LLGLGG","LLGGLG","LLGGGL","LGLLGG","LGGLLG","LGGGLL","LGLGLG","LGLGGL","LGGLGL"];
function barcode(v) {
  if (!v) return '<div class="no-bar">无有效十三位主码</div>';
  const inverse = s => [...s].map(c => c === "0" ? "1" : "0").join("");
  let bits = "101";
  for(let i=1;i<=6;i++) bits += parity[v[0]][i-1] === "L" ? lCode[v[i]] : [...inverse(lCode[v[i]])].reverse().join("");
  bits += "01010";
  for(let i=7;i<=12;i++) bits += inverse(lCode[v[i]]);
  bits += "101";
  let bars = "";
  for(let i=0;i<bits.length;i++) if (bits[i] === "1")
    bars += '<rect x="'+i+'" y="0" width="1" height="'+(i<3 || (i>=45 && i<50) || i>=92 ? 32 : 29)+'"/>';
  return '<svg class="barcode" aria-hidden="true" viewBox="0 0 95 32" preserveAspectRatio="none">'+bars+'</svg>';
}
function diff(actual, expected) {
  if (!actual) return "—";
  return [...actual].map((v,i) => expected && expected[i] !== v ? '<b class="different">'+v+'</b>' : v).join("");
}
function slip(title, number, owner, compare, id) {
  return '<div class="slip"><div class="compare-head"><label>'+title+'</label><code>'+id+'</code></div>'+barcode(number?.isbn13)+'<div class="gtin">'+diff(number?.isbn13,compare)+'</div><div class="slip-foot">'+esc(owner)+'</div></div>';
}
function fieldResult(row, key) {
  const issue = row.issues.find(i => i.field === key);
  if (!issue) return key === "price_addon" ? (row[key].trim() ? "五位" : "未提供") :
    row.numbers[key].sourceLength === 10 ? "已转十三位" : "相符";
  if (issue.code === "other_sku") return "版次错配";
  if (issue.code.endsWith("_unconfirmed")) return "号段待核";
  return reasons[issue.code] || "待复核";
}
function originalValue(row, field) {
  const raw = row[field];
  const before = raw.length - raw.trimStart().length;
  const after = raw.length - raw.trimEnd().length;
  const note = !raw || raw.trim() === raw ? "" : raw.trim() ?
    "首尾空白：前 " + before + "、后 " + after : "全为空白，共 " + raw.length + " 个字符";
  return '<div class="raw-cell"><span class="num original" data-field="'+field+'">'+esc(raw || "—").replace(/\r/g,"&#13;")+'</span>'+
    (note ? '<small>'+note+'</small>' : '')+'</div>';
}
function checks(row) {
  return '<div class="checks"><div class="section-head"><h3>来源核对</h3><small>保留输入原文</small></div>'+
    [...numberFields,"price_addon"].map(k => '<div class="check"><label>'+labels[k]+'</label>'+originalValue(row,k)+'<span class="result '+(row.issues.some(i => i.field === k) ? 'warn':'')+'">'+fieldResult(row,k)+'</span></div>').join("")+'</div>';
}
function evidenceText(row) {
  const seen = new Set();
  return numberFields.map(k => {
    const n = row.numbers[k];
    if (!n.isbn13 || seen.has(n.isbn13)) return "";
    seen.add(n.isbn13);
    const sources = numberFields.filter(f => row.numbers[f].isbn13 === n.isbn13).map(f => labels[f]).join("、");
    return '<p><strong>'+sources+' · '+esc(n.range.parts?.join("-") || n.isbn13)+'</strong></p><ul>'+
      n.range.evidence.map((r,i) => '<li>'+(i ? '出版者':'注册组')+' · '+esc(r.prefix)+'，键 <code>'+r.key+'</code>，'+(r.interval ? '命中 <code>'+r.interval+'</code>，长度 '+r.length : '无匹配范围')+'</li>').join("")+'</ul>';
  }).join("") || '<p>没有可分段的书号。</p>';
}
function issueList(row) {
  return '<ul class="issues">'+row.issues.map(i => '<li>'+esc(i.message)+'</li>').join("")+'</ul>';
}
function renderDetail(row) {
  if (!row) { $("detail").innerHTML = ""; return; }
  const expected = row.numbers.registered_isbn;
  const actual = row.numbers.scan_ean;
  const matched = actual.matched_skus || [];
  const owner = matched.length ? matched.join(" / ") : actual.error ? "无法定位" : "清单外书号";
  const target = matched.length === 1 && batch.rows.find(r => r.sku === matched[0]);
  const issue = row.issues.find(i => i.code === "other_sku");
  const message = issue ? labels[issue.field] + "指向 " + issue.matched_skus.join("、") + "，请核对封底文件与版次登记。" :
    row.issues[0]?.message || "登记、封底和扫描主码一致，当前快照已确认分段。";
  const turn = batch.revision?.entries.find(e => e.sku === row.sku);
  const flag = row.issues.length ? "" : " good";
  const basisNote = turn?.status === "reference_changed" ? '<div class="callout"><strong>登记基准变更　</strong>本次书名、装帧或登记书号与初校不同，请查验登记簿。</div>' :
    turn?.status === "added" ? '<div class="callout"><strong>新收版次　</strong>初校清单没有该 SKU，请核对新增委托。</div>' : '';
  $("detail").innerHTML = '<div class="detail-title"><div><div class="meta">'+esc(row.sku)+'</div><h2>'+esc(row.title)+' <span>· '+esc(row.binding)+'</span></h2></div><span class="badge'+flag+'">'+shortStatus(row)+'</span></div>'+
    '<div class="comparison">'+slip("登记主码",expected,row.sku+' / '+row.binding,null,"EXPECTED")+slip("扫描主码",actual,owner+(target ? " / "+target.binding : ""),expected.isbn13,"SCANNED")+'</div>'+
    '<div class="callout'+flag+'"><strong>'+stateName(row)+'　</strong>'+esc(message)+'</div>'+basisNote+checks(row)+
    '<details class="trace"><summary>查看范围依据与问题明细</summary><p>条码图按有效输入文本重绘。范围证据来自快照 '+esc(batch.snapshot.serial)+'。</p>'+evidenceText(row)+(row.issues.length ? issueList(row) : '')+'</details>';
}
function model() {
  const {serial,date,source} = batch.snapshot;
  return {schema:"edition-proof/1",teaching_sample:batch.isDemo,snapshot:{serial,date,source},files:batch.files,
    summary:{editions:batch.rows.length,needs_review:batch.rows.filter(r => r.issues.length).length},
    issues:batch.rows.flatMap(r => r.issues),editions:batch.rows,...(batch.revision ? {revision:batch.revision} : {})};
}
function printable() {
  const m = model();
  const handoff = m.revision ? '<section id="revision-report"><h2>改稿交接</h2><p>'+reviewSummary(m.revision)+'</p><p>初校清单 SHA-256 '+esc(m.revision.baseline_file.sha256)+'</p>'+reviewLedger(m.revision)+'</section>' : "";
  return '<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>封底书号校样 · '+esc(m.snapshot.serial)+'</title><style>body{font:15px/1.65 system-ui,sans-serif;color:#203038;max-width:850px;margin:30px auto;padding:0 18px}h1,h2{font-family:serif}h2{border-top:2px solid;padding-top:13px}.check{display:grid;grid-template-columns:6em 1fr auto;border-bottom:1px solid #ddd;gap:10px;padding:4px}.section-head{display:flex;align-items:center;gap:15px}.num,code{font-family:monospace;overflow-wrap:anywhere}.original{white-space:pre-wrap}.raw-cell small{display:block;color:#5c625e}.handoff-item{break-inside:avoid;border-top:1px solid #ccc;padding:6px 0}.handoff-item p,.handoff-item ul{margin:3px 0}.handoff-item code{white-space:pre-wrap}.issues,.warn{color:#81351f}article{break-inside:avoid}p{overflow-wrap:anywhere}button{padding:6px 16px}@media print{button{display:none}body{margin:0;font-size:10pt}@page{margin:14mm}}</style><h1>封底书号校样</h1><button onclick="window.print()">打印 / 保存 PDF</button><p>'+esc(batch.isDemo ? "自制教学范围" : "导入范围快照")+' · '+esc(m.snapshot.source)+' · '+esc(m.snapshot.serial)+' · '+esc(m.snapshot.date)+'</p><p>'+m.summary.editions+' 个版次，'+m.summary.needs_review+' 个待复核。范围确认仅表明分段有依据，版次归属以出版社登记簿为准。</p><p>范围文件 '+esc(m.files.xml.name)+' · SHA-256 '+esc(m.files.xml.sha256)+'<br>版次清单 '+esc(m.files.csv.name)+' · SHA-256 '+esc(m.files.csv.sha256)+'</p>'+
    handoff+batch.rows.map(r => '<article><h2>'+esc(r.sku)+' · '+esc(r.title)+' / '+esc(r.binding)+'</h2><p>'+shortStatus(r)+'</p>'+checks(r)+(r.issues.length ? issueList(r) : '')+'<h3>范围命中依据</h3>'+evidenceText(r)+'</article>').join("")+'</html>';
}
function download(name, content, type) {
  const url = URL.createObjectURL(new Blob([content], {type:type+";charset=utf-8"}));
  const a=document.createElement("a"); a.href=url; a.download=name; a.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
function exportName(ext) {
  return "edition-proof-"+(batch.revision ? "revision-" : "")+batch.snapshot.serial.replace(/[^a-zA-Z0-9_-]/g,"_").slice(0,80)+ext;
}
async function fileInfo(file) {
  const bytes = await file.arrayBuffer();
  const sha = await crypto.subtle.digest("SHA-256",bytes);
  return {text:new TextDecoder("utf-8",{fatal:true}).decode(bytes),info:{name:file.name,sha256:Array.from(new Uint8Array(sha),b => b.toString(16).padStart(2,"0")).join("")}};
}
async function loadFiles(xml,csv,isDemo) {
  const [a,b] = await Promise.all([fileInfo(xml),fileInfo(csv)]);
  const snapshot = parseSnapshot(a.text), rows = reconcile(parseManifest(b.text),snapshot);
  setup(snapshot,rows,{xml:a.info,csv:b.info},isDemo);
}
function loadDemo() {
  return loadFiles(new File([teachingSample.xml],"teaching-ranges.xml"),new File([teachingSample.csv],"editions.csv"),true);
}
$("rows").addEventListener("click",e => { const item=e.target.closest("[data-sku]"); if(item){selected=item.dataset.sku;renderList();$("rows").querySelector('[aria-current="true"]')?.focus({preventScroll:true});} });
$("filters").addEventListener("click",e => {if(e.target.dataset.filter){filter=e.target.dataset.filter;renderList();$("filters").querySelector('[aria-pressed="true"]').focus();}});
function stepEdition(offset) {
  const rows = visible();
  const next = rows[rows.findIndex(r => r.sku === selected) + offset];
  if (!next) return;
  selected = next.sku;
  renderList();
  const list = $("rows"), card = list.querySelector('[aria-current="true"]');
  list.scrollLeft += card.getBoundingClientRect().left - list.getBoundingClientRect().left;
}
$("prev-edition").onclick = () => stepEdition(-1);
$("next-edition").onclick = () => stepEdition(1);
$("search").addEventListener("input",renderList);
$("home").onclick = () => {window.scrollTo(0,0);$("search").focus();};
$("json").onclick = () => download(exportName(".json"),JSON.stringify(model(),null,2),"application/json");
$("print").onclick = () => download(exportName(".html"),printable(),"text/html");
$("import").onclick = () => {$("failure").textContent="";$("importer").showModal();};
$("revision-open").onclick = () => {
  $("revision-base").textContent = "初校清单 " + batch.baseline.file.name + "，快照 " + batch.snapshot.serial + "。";
  $("revision-error").textContent="";
  $("revision-dialog").showModal();
};
$("revision-form").onsubmit = async e => {
  e.preventDefault();
  const source=batch, submit=$("revision-submit");
  submit.disabled=true;
  try {
    const revised=await fileInfo($("revision-file").files[0]);
    const rows=reconcile(parseManifest(revised.text),source.snapshot);
    const revision=compareRounds(source.baseline,rows,revised.info,source.files.xml);
    if (batch!==source || !$("revision-dialog").open) return;
    setup(source.snapshot,rows,{xml:source.files.xml,csv:revised.info},source.isDemo,source.baseline,revision);
    $("revision-dialog").close();
    $("revision-form").reset();
    $("handoff").scrollIntoView({block:"start"});
  } catch (error) {
    $("revision-error").textContent="复校失败。"+error.message+" 当前批次仍可使用。";
  } finally {submit.disabled=false;}
};
$("help").onclick = () => $("guide").showModal();
document.querySelectorAll(".close").forEach(b => b.onclick = () => b.closest("dialog").close());
$("reset").onclick = async () => {await loadDemo();$("guide").close();};
$("import-form").onsubmit = async e => {
  e.preventDefault();
  const form=$("import-form"), submit=$("submit");
  submit.disabled=true;
  try {
    await loadFiles($("xmlfile").files[0],$("csvfile").files[0],false);
    $("importer").close();form.reset();
  } catch(error) {
    $("failure").textContent="导入失败。"+error.message+" 当前校样仍可使用。";
  } finally {submit.disabled=false;}
};
loadDemo().catch(error => {$("summary").textContent="加载失败："+error.message+"。请在本机浏览器直接打开本文件，或通过 localhost 运行。";});

