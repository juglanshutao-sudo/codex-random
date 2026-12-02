"use strict";
const FruitArt = (() => {
  const drawings=[
    '<path fill="#ac5141" d="M24 16c-7-4-16-1-17 7-2 9 4 18 10 19 4 1 5-2 8-1 3 1 6 2 10-2 5-5 9-16 3-22-3-3-9-4-14-1z"/><path fill="#76845c" d="M24 13C18 4 12 6 9 5c2 5 7 10 15 8z"/><path d="M24 17c0-4 1-8 4-11m-10 9c4 2 8 2 11 0m6 6c4 5 1 13-2 16m0-11c1 4-1 8-2 10M11 26c0-4 2-6 4-7"/><path d="M13 28c-.5-2 0-5 1-6" stroke="#edb8a1"/>',
    '<path fill="#b9b55f" d="M23 13c-5 0-4 8-8 13-3 3-8 7-6 12 2 8 25 9 29 0 3-6-3-11-7-16-3-4-2-9-8-9z"/><path fill="#76845c" d="M24 11c1-7 8-6 13-9-1 5-4 10-13 9z"/><path d="M24 15c0-5-1-8-3-11m12 25c4 5 4 9-1 12m-1-8c3 4 2 5 0 7m-17-5c1-3 4-5 5-9"/><g fill="#6e7245" stroke="none"><circle cx="18" cy="36" r=".9"/><circle cx="16" cy="39" r=".75"/><circle cx="22" cy="39" r=".9"/><circle cx="20" cy="31" r=".7"/></g>',
    '<path fill="#87768a" d="M26 15c11-3 17 7 13 16-3 8-13 14-20 12-9-3-11-11-7-19 3-7 7-10 14-9z"/><path fill="#788b67" d="M26 12C23 5 16 4 10 5c3 5 9 9 16 7z"/><path d="M25 16c2-6 5-10 9-11m-6 13c-6 4-12 16-9 22m16-18c3 7-2 13-5 16m2-9c0 3-2 5-3 7"/><path stroke="#cbbdca" d="M15 30c1-5 4-8 7-11"/>',
    '<path fill="#d5a851" d="M25 15c6-3 10 0 12 6 2 4 6 4 4 11-1 7-7 12-13 10-6 3-18-1-19-9-2-4 2-8 3-12 2-5 7-8 13-6z"/><path fill="#7f905d" d="M23 13c4-8 12-7 16-8-3 6-9 9-16 8z"/><path d="M24 16c0-5-1-9-4-12m0 14c3 2 7 2 10-1m5 5c5 5 4 10 0 15m-1-8c2 3 1 5-1 7m-20-5c-1-3 2-6 3-8"/><path stroke="#f4d59a" d="M18 20c-3 2-3 4-3 6"/>'
  ];
  return i=>'<svg viewBox="0 0 48 48" aria-hidden="true" focusable="false"><g stroke="#4c503e" stroke-width="1.45" stroke-linejoin="round" stroke-linecap="round" fill="none">'+drawings[i]+'</g></svg>';
})();
