const input = document.querySelector('#typeText');
const slider = document.querySelector('#axis');
const value = document.querySelector('#value');
const preview = document.querySelector('#preview');
const message = document.querySelector('#message');
const repertoire = new Set(Array.from("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789.,:;!?-–—/()[]+=#%&'\"→←° \n\u00a0"));
function fitPreview() {
  preview.style.fontSize = '';
  const max = parseFloat(getComputedStyle(preview).fontSize);
  const height = preview.parentElement.clientHeight;
  if (preview.scrollHeight <= height) {
    preview.removeAttribute('tabindex');
    return;
  }
  let low = 16;
  let high = Math.ceil(max);
  while (low < high) {
    const mid = Math.ceil((low + high) / 2);
    preview.style.fontSize = mid + 'px';
    if (preview.scrollHeight <= height) low = mid;
    else high = mid - 1;
  }
  preview.style.fontSize = low + 'px';
  if (preview.scrollHeight > height) preview.tabIndex = 0;
  else preview.removeAttribute('tabindex');
}
function updateText() {
  const text = input.value;
  const missing = [...new Set(Array.from(text).filter(char => !repertoire.has(char)))];
  const visible = text.trim() || 'METER\nTYPE';
  preview.textContent = visible;
  fitPreview();
  document.querySelectorAll('.proof p').forEach(p => { p.textContent = visible.replace(/\s+/g, ' '); });
  message.textContent = missing.length
    ? `System fallback for ${missing.join(' ')}.`
    : (text.trim() ? '' : 'Showing the default sample until you type.');
}
function updateAxis() {
  document.documentElement.style.setProperty('--aper', slider.value);
  value.textContent = slider.value.padStart(3, '0');
}
input.addEventListener('input', updateText);
slider.addEventListener('input', updateAxis);
updateText();
updateAxis();
new ResizeObserver(fitPreview).observe(preview.parentElement);
document.fonts.ready.then(fitPreview);
