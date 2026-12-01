globalThis.MobileStudies = [
  {
    id: 'red-meridian',
    title: '赤昼',
    en: 'Red Meridian',
    arms: [
      {
        id: 'root', name: '日轴', span: 52, mass: 10, rise: 5, start: 45,
        loads: [
          { at: 3, drop: 12, leaf: 'sun' },
          { at: 43, drop: 29, leaf: 'stone' },
          { at: 97, drop: 5, arm: 'branch' }
        ]
      },
      {
        id: 'branch', name: '风枝', span: 27, mass: 8, rise: 4.5, start: 42,
        loads: [
          { at: 4, drop: 6, leaf: 'sail' },
          { at: 96, drop: 14, leaf: 'fin' }
        ]
      }
    ],
    leaves: {
      sun:   { name: '朱日', mass: 64, shape: 'disc', color: '#ce4a32', size: 16 },
      stone: { name: '墨石', mass: 11, shape: 'pebble', color: '#263836', size: 7 },
      sail:  { name: '玄帆', mass: 23, shape: 'sail', color: '#263836', size: 12 },
      fin:   { name: '青鳍', mass: 17, shape: 'fin', color: '#477a70', size: 12 }
    }
  },
  {
    id: 'blue-tides',
    title: '蓝汐',
    en: 'Blue Tides',
    arms: [
      {
        id: 'root', name: '潮轴', span: 56, mass: 12, rise: 6, start: 44,
        loads: [
          { at: 5, drop: 15, arm: 'ebb' },
          { at: 95, drop: 5, arm: 'flood' }
        ]
      },
      {
        id: 'ebb', name: '退潮枝', span: 29, mass: 8, rise: 4, start: 52,
        loads: [
          { at: 4, drop: 6, leaf: 'shell' },
          { at: 96, drop: 14, leaf: 'wave' }
        ]
      },
      {
        id: 'flood', name: '涨潮枝', span: 25, mass: 7, rise: 4, start: 42,
        loads: [
          { at: 5, drop: 6, leaf: 'shoal' },
          { at: 95, drop: 18, leaf: 'buoy' }
        ]
      }
    ],
    leaves: {
      shell: { name: '金贝', mass: 31, shape: 'fan', color: '#d5a349', size: 13 },
      wave:  { name: '青浪', mass: 38, shape: 'crescent', color: '#477a70', size: 15 },
      shoal: { name: '潮眼', mass: 29, shape: 'lens', color: '#477a70', size: 13 },
      buoy:  { name: '墨浮', mass: 17, shape: 'pebble', color: '#263836', size: 9 }
    }
  },
  {
    id: 'flock-study',
    title: '鸟群',
    en: 'Flock Study',
    arms: [
      {
        id: 'root', name: '天际轴', span: 52, mass: 12, rise: 6, start: 34,
        loads: [
          { at: 5, drop: 5, arm: 'flight' },
          { at: 95, drop: 13, leaf: 'kite' }
        ]
      },
      {
        id: 'flight', name: '回旋枝', span: 38, mass: 8, rise: 5, start: 70,
        loads: [
          { at: 5, drop: 14, leaf: 'raven' },
          { at: 95, drop: 5, arm: 'glide' }
        ]
      },
      {
        id: 'glide', name: '滑翔枝', span: 30, mass: 7, rise: 4, start: 41,
        loads: [
          { at: 4, drop: 7, arm: 'wing' },
          { at: 96, drop: 7, leaf: 'swift' }
        ]
      },
      {
        id: 'wing', name: '翼尖枝', span: 21, mass: 5, rise: 3, start: 56,
        loads: [
          { at: 4, drop: 6, leaf: 'tern' },
          { at: 96, drop: 10, leaf: 'wren' }
        ]
      }
    ],
    leaves: {
      kite:  { name: '赤鸢', mass: 46, shape: 'sail', color: '#ce4a32', size: 16 },
      raven: { name: '渡鸦', mass: 24, shape: 'fan', color: '#263836', size: 13 },
      swift: { name: '雨燕', mass: 22, shape: 'fin', color: '#263836', size: 12 },
      tern:  { name: '白额燕鸥', mass: 12, shape: 'arch', color: '#477a70', size: 8 },
      wren:  { name: '金鹪鹩', mass: 15, shape: 'lens', color: '#d5a349', size: 9 }
    }
  }
];

if (typeof module !== 'undefined' && module.exports) {
  module.exports = globalThis.MobileStudies;
}
