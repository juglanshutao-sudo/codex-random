import {marks} from './engine.mjs';
import {rune,icon} from './art.mjs';
let language='zh';
try { language=localStorage.getItem('kilnshelf-language')==='en'?'en':'zh'; } catch {}
export const tr=(en,zh)=>language==='en'?en:zh;
export const markName=i=>tr(marks[i],['太阳','叶片','水波','种子'][i]);
export const shelfName=(l,i)=>tr(l.title,['赭色花园','芦苇水岸','种子陶罐','潮纹青釉','夜色果园','余烬花冠'][i]);
export function toggleLanguage(){
  language=tr('zh','en');
  try{localStorage.setItem('kilnshelf-language',language);}catch{}
  translatePage();
}
export function translatePage(){
  document.documentElement.lang=tr('en','zh-CN');
  document.title=tr('Kiln Shelf · Ceramic tile puzzles','窑架 · 双面陶片谜题');
  document.querySelectorAll('[data-en]').forEach(el=>el.textContent=tr(el.dataset.en,el.dataset.zh));
  document.getElementById('language').textContent=tr('中文','English');
  document.getElementById('language').lang=tr('zh-CN','en');
  document.getElementById('board').ariaLabel=tr('Kiln shelf. Arrow keys select a tile, R turns, F flips.','窑架。方向键选陶片，R 旋转，F 翻面。');
  document.getElementById('close').ariaLabel=tr('Close dialog','关闭对话框');
}
export function guideBody(){
  const guide=tr(
    '<h2>Read the firing slip</h2><ol><li>Tap a tile to select it. <b>Turn 90°</b> rotates it clockwise. <b>Flip</b> turns it over left to right: sun swaps with wave, leaf with seed.</li><li>Make every touching pair of runes agree. A small × marks an open seam.</li><li>Read the <b>right edge of each tile</b> in a row from left to right. Read the <b>bottom edge of each tile</b> in a column from top to bottom. The firing slip gives their order. A dot accepts any rune.</li></ol>',
    '<h2>怎样读烧制单</h2><ol><li>轻触陶片选中它。<b>顺转</b>让陶片顺时针转 90°。<b>翻面</b>会左右镜像，太阳与水波互换，叶片与种子互换。</li><li>让相邻陶片接缝两侧的符文相同。橙色 × 标出尚未吻合的缝。</li><li>每行从左到右读<b>每片的右边</b>，每列从上到下读<b>每片的下边</b>，顺序与烧制单相同。圆点接受任意符文。</li></ol>');
  const legend='<div class="legend">'+marks.map((_,i)=>'<span>'+rune(i)+' '+markName(i)+'</span>').join('')+'</div>';
  return guide+legend+tr('<p>Finish at the minimum for three stars, or within three extra moves for two stars. Every finish earns one star. A hint suggests one step of a shortest route. Hints and undo are free.</p><p>With the board focused, use arrow keys to select, R to turn, F to flip and Z to undo.</p>',
    '<p>以最少步完成获三星，多一至三步获二星，其余完成获一星。提示会指出当前最短解的下一步；提示和撤销都免费。</p><p>键盘焦点在棋盘时，用方向键选片，R 顺转，F 翻面，Z 撤销。</p>');
}
