'use strict';
const NS = 'http://www.w3.org/2000/svg';
const NUMBER = '[+-]?(?:[0-9]+(?:\\.[0-9]*)?|\\.[0-9]+)(?:[eE][+-]?[0-9]+)?';
const listPattern = new RegExp('^' + NUMBER + '(?:\\s*,\\s*|\\s+)' + NUMBER +
  '(?:\\s*,\\s*|\\s+)' + NUMBER + '(?:\\s*,\\s*|\\s+)' + NUMBER + '$');

function viewBox(value) {
  if (!value || !listPattern.test(value.trim())) throw new Error('viewBox 需要四个以空格或逗号分隔的数值。');
  const box = value.trim().split(/[\s,]+/).map(Number);
  if (box.some(v => !Number.isFinite(v) || Math.abs(v) > 1e9) ||
      box.slice(2).some(v => v < 1e-6)) throw new Error('viewBox 的宽高须 ≥ 0.000001，各值绝对值须 ≤ 10⁹。');
  return box;
}

function aspect(value) {
  if (value == null) return ['xMidYMid','meet'];
  const match = /^(none|x(?:Min|Mid|Max)Y(?:Min|Mid|Max))(?:\s+(meet|slice))?$/.exec(value.trim());
  if (!match) throw new Error('preserveAspectRatio 需要有效的对齐值及可选的 meet 或 slice。');
  return [match[1],match[2] || 'meet'];
}

function fit(box, width, height, rule) {
  if (![width,height].every(v => Number.isFinite(v) && v > 0)) throw new Error('视口宽高须为正数。');
  const [x,y,w,h] = box;
  const [alignment,mode] = aspect(rule);
  const factors = { Min: 0, Mid: 0.5, Max: 1 };
  let sx = width / w;
  let sy = height / h;
  let left = 0;
  let top = 0;
  if (alignment !== 'none') {
    sx = sy = mode === 'slice' ? Math.max(sx,sy) : Math.min(sx,sy);
    left = (width - w * sx) * factors[alignment.slice(1,4)];
    top = (height - h * sy) * factors[alignment.slice(5)];
  }
  const right = width - left - w * sx;
  const bottom = height - top - h * sy;
  return {
    matrix: [sx,sy,left-x*sx,top-y*sy],
    padding: [left,top,right,bottom].map(v => Math.max(0,v)),
    crop: [left/sx,top/sy,right/sx,bottom/sy].map(v => Math.max(0,-v))
  };
}

function intersect(a,b) {
  if (!a || !b) return null;
  const x = Math.max(a[0],b[0]);
  const y = Math.max(a[1],b[1]);
  const right = Math.min(a[0]+a[2],b[0]+b[2]);
  const bottom = Math.min(a[1]+a[3],b[1]+b[3]);
  return right > x && bottom > y ? [x,y,right-x,bottom-y] : null;
}

function scopedVisibility(viewport,matrix,box,parentClip) {
  const effectiveViewport = parentClip === undefined ? viewport : intersect(viewport,parentClip);
  const [sx,sy,tx,ty] = matrix;
  const [x,y,w,h] = box;
  const sourceInRoot = [x*sx+tx,y*sy+ty,w*sx,h*sy];
  const visible = intersect(effectiveViewport,sourceInRoot);
  return {
    effectiveViewport,
    visibleSource: visible ? [(visible[0]-tx)/sx,(visible[1]-ty)/sy,visible[2]/sx,visible[3]/sy] : null,
    ancestorClipped: parentClip !== undefined && (
      !effectiveViewport || effectiveViewport.some((value,i) => Math.abs(value-viewport[i]) > 1e-9))
  };
}

const SHAPES = new Set(['svg','g','path','rect','circle','ellipse','line','polyline','polygon']);
const GEOMETRY = new Set(['x','y','width','height','rx','ry','cx','cy','r','x1','x2','y1','y2']);
const PAINT = /^(?:#[0-9a-f]{3,8}|[a-z]+|rgba?\([0-9.,% /+-]+\))$/i;
const NUMERIC = new RegExp('^' + NUMBER + '(?:px|%)?$','i');

function safeSVG(source) {
  if (source.length > 200000) throw new Error('SVG 输入上限为 200,000 字符。');
  if (/<!DOCTYPE|<!ENTITY/i.test(source)) throw new Error('SVG 须省略 DOCTYPE 和 ENTITY。');
  const doc = new DOMParser().parseFromString(source,'image/svg+xml');
  if (doc.documentElement.localName !== 'svg' || doc.querySelector('parsererror') ||
      ![null,NS].includes(doc.documentElement.namespaceURI)) throw new Error('请输入有效的 SVG XML。');
  const skipped = new Set();
  const scopes = [];
  let count = 0;
  function copy(node, parent, depth) {
    if (++count > 2500 || depth > 50) throw new Error('SVG 上限为 2,500 个图元和 50 层。');
    const tag = node.localName;
    if (!SHAPES.has(tag) || ![null,NS].includes(node.namespaceURI)) {
      skipped.add(tag);
      return null;
    }
    const clean = document.createElementNS(NS,tag);
    for (const {name,value,namespaceURI} of node.attributes) {
      if (namespaceURI) continue;
      if (tag === 'svg' && ['viewBox','preserveAspectRatio'].includes(name)) clean.setAttribute(name,value);
      else if (GEOMETRY.has(name) && NUMERIC.test(value.trim())) clean.setAttribute(name,value);
      else if ((name === 'fill' || name === 'stroke') && PAINT.test(value)) clean.setAttribute(name,value);
      else if ((name === 'd' || name === 'points') && /^[a-z0-9.,\s+\-]+$/i.test(value)) clean.setAttribute(name,value);
      else if (['stroke-width','opacity','fill-opacity','stroke-opacity'].includes(name) && NUMERIC.test(value.trim())) clean.setAttribute(name,value);
      else if (name === 'fill-rule' && /^(evenodd|nonzero)$/.test(value)) clean.setAttribute(name,value);
      else if (tag !== 'svg' && tag !== 'g' && name === 'transform' && /^[a-z0-9(),.\s+\-]+$/i.test(value)) clean.setAttribute(name,value);
      else skipped.add('@'+name);
    }
    let scope = parent;
    if (tag === 'svg') {
      if (!node.hasAttribute('viewBox')) {
        if (!parent) throw new Error('根 SVG 需要 viewBox。缺少 viewBox 时无法推导跨视口缩放。');
        skipped.add('svg（缺少 viewBox）');
        return null;
      }
      const rawAspect = node.getAttribute('preserveAspectRatio');
      const box = viewBox(node.getAttribute('viewBox'));
      aspect(rawAspect);
      const geometry = ['x','y','width','height'].map((key,i) => {
        if (!parent) return 0;
        const raw = node.getAttribute(key) ?? (i < 2 ? '0' : '');
        const trimmed = raw.trim();
        const n = Number(trimmed.replace(/px$/i,''));
        if (!trimmed || !NUMERIC.test(trimmed) || trimmed.includes('%') || !Number.isFinite(n) ||
            Math.abs(n) > 1e6 || (i >= 2 && n <= 0)) throw new Error('嵌套 SVG 需要正数 width/height 及可选 x/y（用户单位或 px）。');
        clean.setAttribute(key,trimmed);
        return n;
      });
      scope = { index: scopes.length, parent, box, rawAspect, geometry, element: clean };
      clean.dataset.lensScope = String(scope.index);
      scopes.push(scope);
      clean.style.overflow = 'hidden';
    }
    if (tag === 'svg' || tag === 'g') for (const child of node.children) {
      const result = copy(child,scope,depth+1);
      if (result) clean.append(result);
    }
    return clean;
  }
  const element = copy(doc.documentElement,null,0);
  return {element, scopes, skipped:[...skipped].sort()};
}

if (typeof module !== 'undefined') module.exports = { fit, aspect, viewBox, scopedVisibility };
