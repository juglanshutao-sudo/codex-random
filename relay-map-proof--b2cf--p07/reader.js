const cert = JSON.parse(document.getElementById('proof').textContent);
const picker = document.getElementById('picker');
const resetKey = 'relay-map:' + cert.sha256 + ':' + cert.selection.join(',') + ':' + (cert.reference || '');
function selectTeam(key) {
  if (!document.getElementById(key)) key = initial;
  picker.value = key;
  for (const card of document.querySelectorAll('article')) card.hidden = card.id !== key;
  for (const btn of document.querySelectorAll('[data-team]')) btn.setAttribute('aria-current', String(btn.dataset.team === key));
  try { localStorage.setItem(resetKey, key); } catch (_) {}
}
let last = initial;
try { last = localStorage.getItem(resetKey) || initial; } catch (_) {}
selectTeam(last);
picker.onchange = () => selectTeam(picker.value);
for (const btn of document.querySelectorAll('[data-team]')) btn.onclick = () => selectTeam(btn.dataset.team);
document.getElementById('print').onclick = () => window.print();
document.getElementById('save').onclick = () => {
  const url = URL.createObjectURL(new Blob([JSON.stringify(cert,null,2)], {type:'application/json'}));
  const a = document.createElement('a');
  a.href=url; a.download='relay-proof.json'; a.click();
  setTimeout(() => URL.revokeObjectURL(url),1500);
};
