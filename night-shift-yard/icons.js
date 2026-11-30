// Compact line icons share one optical weight with the instrument controls.
(function () {
  const paths = {
    routes: '<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M9 4v16m4-11h4m-4 5h4"/>',
    book: '<path d="M3 5.5c3.2-.9 6.1-.5 9 1.5 2.6-2 5.7-2.4 9-1.5v13c-3.5-.9-6.6-.2-9 1.5-2.7-1.7-5.7-2.4-9-1.5zm9 2V20"/>',
    play: '<path d="m7 4.5 12 7.5L7 19.5z" fill="currentColor" stroke="none"/>',
    pause: '<path d="M7 5v14m10-14v14" stroke-width="4"/>',
    rewind: '<path d="M5 5v14m13-13-8 6 8 6z"/>',
    step: '<path d="M19 5v14M6 6l8 6-8 6z"/>',
    reset: '<path d="M4 10a8 8 0 1 1 1 7M4 4v6h6"/>',
    sound: '<path d="m3 9 5 0 5-4v14l-5-4H3zm14-1a6 6 0 0 1 0 8m3-11a10 10 0 0 1 0 14"/>',
    mute: '<path d="m3 9 5 0 5-4v14l-5-4H3zm14 0 5 6m0-6-5 6"/>',
    switch: '<path d="M6 20v-7l5-5V4m-5 9h6l6-6V4"/><circle cx="6" cy="20" r="1.5"/>',
    signal: '<path d="M3 15h5l5-6h8M8 15h13"/>',
    timeline: '<path d="M3 12h18M5 8v8m5-6v4m5-6v8m5-6v4"/>',
    pencil: '<path d="m4 16-1 5 5-1L20 8l-4-4zm9-9 4 4M3 21l3-3"/>',
    close: '<path d="m6 6 12 12M6 18 18 6"/>'
  };
  globalThis.YardIcon = (name, size = 20) => '<svg aria-hidden="true" focusable="false" width="' + size + '" height="' + size + '" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">' + (paths[name] || '') + '</svg>';
  document.querySelectorAll('[data-icon]').forEach(element => {
    element.innerHTML = YardIcon(element.dataset.icon, element.dataset.size || 19);
  });
})();
