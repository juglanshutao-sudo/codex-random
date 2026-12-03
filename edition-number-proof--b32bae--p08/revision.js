"use strict";

const revisionLabels = {
  cleared: "本轮消项", open: "仍待复核", new_issues: "新检出问题", clean: "持续相符",
  reference_changed: "登记基准变更", not_returned: "未交回", added: "新收版次"
};
const changeLabels = {sku:"SKU",title:"书名",binding:"装帧",...labels};
function issueKey(issue) {
  return JSON.stringify([issue.field,issue.code,[...issue.matched_skus].sort()]);
}
function diffIssues(left, right) {
  const other = new Set(right.map(issueKey));
  return left.filter(i => !other.has(issueKey(i)));
}
function changedBasis(a,b) {
  const registered = row => row.numbers.registered_isbn.isbn13 || row.registered_isbn.trim();
  return a.title !== b.title || a.binding !== b.binding || registered(a) !== registered(b);
}
function compareEntry(before, after) {
  const sku = (after || before).sku;
  const oldIssues = before?.issues || [], newIssues = after?.issues || [];
  // A missing return provides no evidence that a previous issue has cleared.
  const gone = before && after ? diffIssues(oldIssues,newIssues) : [];
  const fresh = after ? diffIssues(newIssues,oldIssues) : [];
  const changes = before && after ? fields.filter(k => before.raw[k] !== after.raw[k])
    .map(field => ({field,before:before.raw[field],after:after.raw[field]})) : [];
  let status;
  if (!after) status="not_returned";
  else if (!before) status="added";
  else if (changedBasis(before,after)) status="reference_changed";
  else if (fresh.length) status="new_issues";
  else if (newIssues.length) status="open";
  else if (oldIssues.length) status="cleared";
  else status="clean";
  return {sku,status,title:(after || before).title,binding:(after || before).binding,changes,
    previous_issues:oldIssues,current_issues:after ? newIssues : null,no_longer_detected:gone,newly_detected:fresh,
    previous_raw:before?.raw ?? null,current_raw:after?.raw ?? null};
}
function compareRounds(baseline, revisedRows, newFile, snapshotFile) {
  const first = new Map(baseline.rows.map(r => [r.sku,r]));
  const second = new Map(revisedRows.map(r => [r.sku,r]));
  const skus = new Set([...first.keys(),...second.keys()]);
  const entries = [...skus].map(sku => compareEntry(first.get(sku),second.get(sku)));
  const counts = Object.fromEntries(Object.keys(revisionLabels).map(k => [k,0]));
  entries.forEach(e => counts[e.status]++);
  return {baseline_file:baseline.file,revised_file:newFile,range_file:snapshotFile,counts,entries};
}
function reviewSummary(revision) {
  return Object.entries(revision.counts).filter(([,count]) => count).map(([key,count]) => revisionLabels[key]+" "+count).join("　/　");
}
function reviewEntry(entry) {
  const changes = entry.changes.map(c=>'<li><span>'+changeLabels[c.field]+'</span> <code>'+esc(c.before || '（空）')+'</code> → <code>'+esc(c.after || '（空）')+'</code></li>').join('');
  const delta = (title, items) => items.length ? '<p><b>'+title+'</b>　'+items.map(i=>esc(i.message)).join('；')+'</p>' : '';
  let details = changes ? '<ul>'+changes+'</ul>' : '';
  if (entry.status === "not_returned") details += '<p>本轮未收到该 SKU 的记录，需向排版方追补。</p>'+delta('初校记录',entry.previous_issues);
  else {
    if (entry.status === "reference_changed") details += '<p>书名、装帧或规范登记书号已变化，需查验出版社登记簿。</p>';
    details += delta('本轮未再检出',entry.no_longer_detected)+delta('新检出',entry.newly_detected);
  }
  return '<div class="handoff-item"><div><strong>'+esc(entry.sku)+'</strong>　'+esc(entry.title)+' · '+esc(entry.binding)+'　<span>'+revisionLabels[entry.status]+'</span></div>'+details+'</div>';
}
function reviewLedger(revision) {
  return '<p class="ledger-files">初校 '+esc(revision.baseline_file.name)+'　→　改稿 '+esc(revision.revised_file.name)+'</p>'+
    revision.entries.map(reviewEntry).join("");
}

