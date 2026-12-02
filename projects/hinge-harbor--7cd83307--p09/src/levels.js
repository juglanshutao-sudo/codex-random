(function (root) {
  const levels = [
    ['Pilot Wharf', '245163', [1,-1], 2, 5],
    ['Salt Steps', '642513', [1,-1], 3, 6],
    ['Outer Lock', '562143', [-1,1], 4, 7],
    ['Ropewalk', '324516', [1,-1], 5, 8],
    ['East Gantry', '25871364', [1,-1,1], 4, 7],
    ['Ferry Reach', '52483167', [-1,1,-1], 6, 9],
    ['Dry Dock', '86423175', [1,1,-1], 8, 11],
    ['Deepwater', '56384172', [-1,1,1], 11, 13],
  ].map(([name,start,signs,par,limit]) => ({name,start,signs,par,limit}));
  if (typeof module !== 'undefined') module.exports = levels;
  else root.HarborLevels = levels;
})(globalThis);
