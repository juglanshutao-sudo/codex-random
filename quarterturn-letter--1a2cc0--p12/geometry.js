'use strict';

const Quarterturn = (() => {
  const sequence = new Intl.Segmenter('zh', { granularity: 'grapheme' });
  const example = {
    format: 'quarterturn-letter/1', title: '潮汐回邮', direction: 1,
    holes: [0, 6, 7, 14, 17, 22, 24, 27, 32],
    texts: ['潮退时你把船寄给我', '信封里还夹着一粒盐', '我把盐放回蓝色海图', '明早的潮会替我回信']
  };
  const units = text => Array.from(sequence.segment(text), item => item.segment);
  const rotate = n => (n % 6) * 6 + 5 - Math.floor(n / 6);
  function orbit(n) {
    const b = rotate(n), c = rotate(b);
    return [n, b, c, rotate(c)];
  }
  function validate(d) {
    if (!d || d.format !== example.format || typeof d.title !== 'string' ||
        units(d.title).length > 40 || ![1,-1].includes(d.direction) ||
        !Array.isArray(d.texts) || d.texts.length !== 4 ||
        d.texts.some(t => typeof t !== 'string' || t.length > 4000))
      throw Error('手稿格式有误，请选择本工具保存的 JSON。');
    if (!Array.isArray(d.holes) || d.holes.length !== 9 ||
        d.holes.some(n => !Number.isInteger(n) || n < 0 || n > 35) ||
        new Set(d.holes.map(n => Math.min(...orbit(n)))).size !== 9)
      throw Error('纸窗开孔有重叠或遗漏。每组四个同轨位置应开一孔。');
    return { format: example.format, title: d.title, direction: d.direction,
      holes: [...d.holes], texts: [...d.texts] };
  }
  function positions(d, turn) {
    const step = ((turn * d.direction) % 4 + 4) % 4;
    return d.holes.map(n => orbit(n)[step]).sort((a,b) => a-b);
  }
  function problem(t) {
    const glyphs = units(t);
    const count = glyphs.length;
    if (!count) return '待写';
    if (/\s|[\p{Cc}\p{Zl}\p{Zp}]/u.test(t)) return '含空白或控制符';
    if (/[\p{Cs}\p{Bidi_Control}]/u.test(t)) return '含不可排印的控制符';
    // A connector or variation selector is legitimate inside an ink-bearing cluster.
    const nonprinting = /[\p{Default_Ignorable_Code_Point}\p{Cf}\p{M}\u2800]/u;
    const empty = glyphs.findIndex(glyph => Array.from(glyph).every(ch => nonprinting.test(ch)));
    if (empty !== -1) return '第 ' + (empty + 1) + ' 格缺少可见字符';
    if (count > 9) return '超出 ' + (count - 9) + ' 格';
    return '';
  }
  function compile(d) {
    const cells = Array(36).fill('');
    for (let turn=0; turn<4; turn++) {
      const text = units(d.texts[turn]);
      positions(d,turn).forEach((cell,i) => { cells[cell] = text[i] || ''; });
    }
    return cells;
  }
  function move(d, cell) {
    const family = orbit(cell);
    d.holes = d.holes.map(n => family.includes(n) ? cell : n).sort((a,b) => a-b);
  }
  const esc = s => String(s).replace(/[&<>"']/g, ch =>
    ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&apos;'})[ch]);
  const numerals = ['一','二','三','四'];
  function paper(d, type) {
    const mask = type === 'mask';
    const cells = compile(d);
    const lines = [];
    const square = (x,y,w,attr) => '<rect x="'+x+'" y="'+y+'" width="'+w+'" height="'+w+'" '+attr+'/>';
    const word = (x,y,text,size,extra='') => '<text x="'+x+'" y="'+y+'" font-size="'+size+'" text-anchor="middle" '+extra+'>'+esc(text)+'</text>';
    lines.push(square(20,20,140,'fill="white" stroke="#302b27" stroke-width=".38"'));
    if (mask) {
      lines.push('<path d="M87 26 L90 21.8 L93 26 Z" fill="#222"/>');
      for (const n of d.holes) {
        const x=30+(n%6)*20, y=30+Math.floor(n/6)*20;
        lines.push(square(x+2,y+2,16,'class="hole" fill="white" stroke="#222" stroke-width=".3"'));
        lines.push('<path d="M'+(x+8)+' '+(y+10)+'h4m-2 -2v4" stroke="#888" stroke-width=".25"/>');
      }
      lines.push(word(90,156.5,'正面 · FACE UP',3.1));
    } else {
      const sides = [[90,16.8],[169,91.4],[90,167.4],[11,91.4]];
      for (let t=0;t<4;t++) {
        const pos=(t*d.direction+4)%4;
        lines.push(word(...sides[pos],numerals[t],4.5));
      }
      for (let n=0;n<36;n++) {
        const x=30+(n%6)*20, y=30+Math.floor(n/6)*20;
        lines.push(square(x,y,20,'fill="none" stroke="#afa99a" stroke-width=".2"'));
        if(cells[n]) lines.push(word(x+10,y+13.4,cells[n],9,'class="glyph"'));
      }
    }
    return '<svg xmlns="http://www.w3.org/2000/svg" width="180mm" height="180mm" viewBox="0 0 180 180" role="img" aria-label="'+(mask?'开孔模板':'混排字页')+'" font-family="Noto Serif CJK SC, Source Han Serif SC, SimSun, serif" fill="#222">'+lines.join('')+'</svg>';
  }
  return { example, units, positions, orbit, problem, compile, move, validate, paper, numerals, esc };
})();
if (typeof module !== 'undefined') module.exports = Quarterturn;
