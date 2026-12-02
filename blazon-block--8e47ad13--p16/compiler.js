/* Blazon Block. Shared deterministic compiler for the proof desk and CLI. */
"use strict";
const Blazon = (() => {
  const inks = {vert:"#21564a", sable:"#282b28", azure:"#375a77", gules:"#aa4939", argent:"#f5ead4", or:"#e5b955", purpure:"#73526a"};
  const layerInks=[...Object.keys(inks),"counterchanged"];
  const outline = "M1.5 1.5H98.5V46C98.5 75 79 98 50 112C21 98 1.5 75 1.5 46Z";
  const stamps = {
    // Asymmetric cuts remain holes in every tincture.
    sprig: "M-3 43Q1 23 2 5Q0 -18 15 -44L19 -43Q9 -21 7 -10Q16 -22 34 -23Q32 -4 7 -3Q7 1 6 6Q16 -3 33 0Q31 15 6 16L4 25Q17 16 31 19Q26 34 2 34L0 44Z M1 21Q-17 22 -27 6Q-7 2 1 15Z M2 2Q-14 1 -22 -16Q-5 -18 3 -5Z M7 -15Q-5 -21 -8 -37Q10 -31 10 -22Z",
    tern: "M-46 4Q-38 -1 -32 -2Q-29 -15 -17 -11L-10 -7Q-2 -18 23 -43Q17 -19 6 -5Q17 -9 34 -16Q22 0 11 6L45 20L21 20L40 34L6 20Q-8 20 -18 12Q-23 5 -32 6Z M-24 -6a1.6 1.6 0 1 0 .1 0Z M-3 5Q4 -1 12 -5Q5 3 -3 8Z",
    key: "M-30 -9a16 16 0 1 1 24 14L15 26L21 20L28 27L22 33L27 38L20 45L-12 12Q-29 16 -35 4Q-40 -4 -30 -9Z M-25 -7a7 7 0 1 0 14 0a7 7 0 1 0 -14 0Z",
    mullet: "M0 -42L10 -12L41 -13L16 6L26 36L0 18L-26 36L-16 6L-41 -13L-10 -12Z",
    crescent: "M-36 -22Q-42 24 -1 36Q39 28 39 -21Q19 7 0 6Q-21 5 -36 -22Z",
    lozenge: "M0 -43L31 0L0 43L-31 0Z M0 -19L-13 0L0 19L13 0Z"
  };
  const ordinaries = {
    chief:"M0 0H100V25H0Z", fess:"M0 37H100V61H0Z", pale:"M38 0H62V100H38Z",
    bend:"M-14 0L11 -3L112 97L90 103Z", chevron:"M0 61L50 28L100 61V78L50 46L0 78Z"
  };
  const regions = {pale:["dexter","sinister"], fess:["chief","base"]};
  const anchors = {heart:[.5,.48,.84], chief:[.5,.133,.25], base:[.5,.76,.33],
    dexter:[.25,.45,.43], sinister:[.75,.45,.43]};
  const esc = v => String(v).replace(/[&<>"']/g, c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&apos;"}[c]));
  class Diagnostic extends Error {
    constructor(line, column, message) {
      super(message);
      this.line = line;
      this.column = column;
    }
  }
  function parse(source) {
    if (typeof source !== "string" || source.length > 100000) throw new Diagnostic(1,1,"A roll may contain up to 100,000 characters.");
    const roots=[], stack=[];
    let offset=0;
    source.split("\n").forEach((raw,index)=>{
      const line=index+1, start=offset;
      offset+=raw.length+1;
      const s=raw.replace(/\r$/,""), indent=s.match(/^ */)[0].length;
      const invalid = s.search(/[^\u0009\u000d\u0020-\ud7ff\ue000-\ufffd\u{10000}-\u{10ffff}]/u);
      if(invalid>=0) throw new Diagnostic(line,invalid+1,"Unsupported control character.");
      const body=s.slice(indent).trimEnd();
      if(!body || body.startsWith("#")) return;
      if(s.includes("\t")) throw new Diagnostic(line,s.indexOf("\t")+1,"Use two spaces for each nesting level.");
      const depth=indent/2;
      if(!Number.isInteger(depth)||depth>stack.length||depth>16) throw new Diagnostic(line,indent+1,"Indent by one two-space step inside a parent (up to 16 levels).");
      const tok=Array.from(body.matchAll(/\S+/g),m=>({v:m[0],col:indent+m.index+1}));
      const node={line,col:indent+1,start:start+indent,end:start+indent+body.length,children:[]};
      const fail=(i,msg)=>{throw new Diagnostic(line,tok[i]?.col??(indent+body.length+1),msg);};
      const word=(i, allowed, label)=>{
        if(!allowed.includes(tok[i]?.v)) fail(i,`Expected ${label}: ${allowed.join(", ")}.`);
        return tok[i].v;
      };
      const end=n=>{if(tok.length!==n) fail(n,"Unexpected extra word.");};
      node.kind=tok[0].v;
      if(node.kind==="plate") {
        const title=body.match(/^plate +"([^"]+)"$/u)?.[1];
        if(!title?.trim()||Array.from(title).length>42) fail(1,'Wrap a title of 1–42 characters in double quotes.');
        node.title=title;
      } else if(node.kind==="field"){
        node.ink=word(1,Object.keys(inks),"a tincture");end(2);
      } else if(node.kind==="divide"){
        node.axis=word(1,Object.keys(regions),"a division");end(2);
      } else if(node.kind==="part"){
        node.name=word(1,Object.values(regions).flat(),"a part");end(2);
      } else if(node.kind==="ordinary"){
        node.shape=word(1,Object.keys(ordinaries),"an ordinary");node.ink=word(2,layerInks,"a layer ink");node.inkColumn=tok[2].col;end(3);
      } else if(node.kind==="charge"){
        node.shape=word(1,Object.keys(stamps),"a charge");node.ink=word(2,layerInks,"a layer ink");node.inkColumn=tok[2].col;
        word(3,["at"],"at");node.at=word(4,Object.keys(anchors),"a position");
        node.facing=tok.length>5?word(5,["upright","reversed","inverted"],"an orientation"):"upright";
        end(tok.length>5?6:5);
      } else fail(0,"Expected plate, field, divide, part, ordinary or charge.");
      stack.length=depth;
      (depth?stack[depth-1].children:roots).push(node);
      stack.push(node);
    });
    const wrong=(n,msg)=>{throw new Diagnostic(n.line,n.col,msg);};
    if(!roots.length) throw new Diagnostic(1,1,'Start with plate "Title".');
    if(roots.length>24) wrong(roots[24],"A roll holds at most 24 plates.");
    function check(n) {
      if(n.kind==="plate"||n.kind==="part"){
        if(!["field","divide"].includes(n.children[0]?.kind)) wrong(n.children[0]??n,"Begin this plate or part with a field or divide.");
        for(const layer of n.children.slice(1)) if(!["ordinary","charge"].includes(layer.kind)) wrong(layer,"After the background, add an ordinary or charge.");
      } else if(n.kind==="divide"){
        const needed=new Set(regions[n.axis]);
        for(const p of n.children) {
          if(p.kind!=="part"||!needed.delete(p.name)) wrong(p,`Use each part once: ${regions[n.axis].join(" and ")}.`);
        }
        n.children.forEach(check);
        if(needed.size) wrong(n,`Missing part: ${[...needed].join(", ")}.`);
        return;
      } else if(n.children.length) wrong(n.children[0],`A ${n.kind} cannot contain another layer.`);
      n.children.forEach(check);
      if(n.kind==="part"||n.kind==="plate"){
        const counters=n.children.filter(layer=>layer.ink==="counterchanged");
        if(counters.length){
          const palette=new Set();
          function collect(background){
            if(background.kind==="field")palette.add(background.ink);
            else background.children.forEach(part=>collect(part.children[0]));
          }
          collect(n.children[0]);
          if(palette.size!==2){
            throw new Diagnostic(counters[0].line,counters[0].inkColumn,
              "Counterchanged needs exactly two field inks in this plate or part.");
          }
        }
      }
    }
    for(const n of roots){if(n.kind!=="plate")wrong(n,"Top-level entries must be plates.");check(n);}
    return roots;
  }
  function split(box,axis,side) {
    const {x,y,w,h}=box;
    return axis==="pale"?{x:x+(side==="sinister"?w/2:0),y,w:w/2,h}
                        :{x,y:y+(side==="base"?h/2:0),w,h:h/2};
  }
  const meta=n=>`data-line="${n.line}" data-column="${n.col}" data-kind="${n.kind}"`;
  const rect=b=>`<rect x="${b.x}" y="${b.y}" width="${b.w}" height="${b.h}"/>`;
  function drawing(plate,prefix) {
    const defs=[`<clipPath id="${prefix}-shield"><path d="${outline}"/></clipPath>`];
    // A stencil may span many leaves. Union each base ink's leaves once per
    // scope so all its counterchanged layers reuse two clip paths.
    function masks(owner,box){
      const byInk=new Map();
      function visit(background,area){
        if(background.kind==="field"){
          if(!byInk.has(background.ink))byInk.set(background.ink,[]);
          byInk.get(background.ink).push(rect(area));
          return;
        }
        for(const part of background.children){
          visit(part.children[0],split(area,background.axis,part.name));
        }
      }
      visit(owner.children[0],box);
      const pair=[...byInk.keys()];
      return pair.map((ink,i)=>{
        const id=`${prefix}-counter-${owner.line}-${i}`;
        defs.push(`<clipPath id="${id}">${byInk.get(ink).join("")}</clipPath>`);
        return {id,color:inks[pair[1-i]]};
      });
    }
    function paint(n,b,counterMasks) {
      if(n.kind==="plate"||n.kind==="part"){
        const local=n.children.some(layer=>layer.ink==="counterchanged")?masks(n,b):null;
        return n.children.map(v=>paint(v,b,local)).join("");
      }
      let shape="";
      if(n.kind==="divide"){
        for(const part of n.children){
          const inside=split(b,n.axis,part.name), id=`${prefix}-part-${part.line}`;
          defs.push(`<clipPath id="${id}">${rect(inside)}</clipPath>`);
          shape+=`<g ${meta(part)} clip-path="url(#${id})">${paint(part,inside)}</g>`;
        }
      } else if(n.kind==="field")shape=rect(b);
      else if(n.kind==="ordinary"){
        shape=`<path transform="translate(${b.x} ${b.y}) scale(${b.w/100} ${b.h/100})" d="${ordinaries[n.shape]}"/>`;
      } else {
        const [ax,ay,size]=anchors[n.at],scale=Math.min(b.w,b.h)*size/100;
        const mirror=n.facing==="reversed"?-1:1,flip=n.facing==="inverted"?-1:1;
        shape=`<path fill-rule="evenodd" transform="translate(${b.x+ax*b.w} ${b.y+ay*b.h}) scale(${scale*mirror*flip} ${scale*flip})" d="${stamps[n.shape]}"/>`;
      }
      if(n.ink==="counterchanged"){
        const halves=counterMasks.map(({id,color})=>
          `<g clip-path="url(#${id})" fill="${color}">${shape}</g>`).join("");
        return `<g ${meta(n)}>${halves}</g>`;
      }
      return `<g ${meta(n)}${n.ink?` fill="${inks[n.ink]}"`:""}>${shape}</g>`;
    }
    const layers=paint(plate,{x:0,y:0,w:100,h:113});
    return `<defs>${defs.join("")}</defs><g ${meta(plate)} clip-path="url(#${prefix}-shield)">${layers}</g><path d="${outline}" fill="none" stroke="#28332c" stroke-width=".9" pointer-events="none"/>`;
  }
  function shield(plate,prefix="proof") {
    return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 114" role="img" aria-label="${esc(plate.title)}"><title>${esc(plate.title)}</title>${drawing(plate,prefix)}</svg>`;
  }
  // Conservative upper widths choose line breaks; longer lines also carry an
  // explicit SVG advance so different fallbacks fit the printed cell.
  function caption(title) {
    const units = Array.from(new Intl.Segmenter(undefined,{granularity:"grapheme"}).segment(title),s=>s.segment);
    const measure = c => {
      if (/^[ ilI.,'!:|]$/.test(c)) return 9;
      if (/^[mw]$/.test(c)) return 19;
      if (/^[a-z0-9]$/.test(c)) return 13;
      if (/^[A-Z]$/.test(c) && !/[MW]/.test(c)) return 18;
      return 23;
    };
    const rows=[];
    while(units.length) {
      let end=0,width=0,lastSpace=-1;
      while(end<units.length && width+measure(units[end])<=202) {
        const c=units[end++];
        width+=measure(c);
        if(c===" ")lastSpace=end-1;
      }
      if(end<units.length && lastSpace>0)end=lastSpace;
      const chars=units.splice(0,Math.max(end,1)).join("").trim();
      while(units[0]===" ")units.shift();
      if(chars)rows.push(chars);
    }
    return rows.map((line,index)=>{
      const estimate=Array.from(line).reduce((a,c)=>a+measure(c),0);
      const wideText=/[^a-z .'-]|[mw]{3,}/i.test(line);
      const fit=estimate>=158 && wideText?` textLength="${Math.min(205,estimate)}" lengthAdjust="spacingAndGlyphs"`:"";
      return `<text data-caption="true" x="116" y="${280+index*23}" text-anchor="middle" font-family="Georgia,serif" font-size="21"${fit}>${esc(line)}</text>`;
    });
  }
  function atlas(source) {
    const plates=parse(source),columns=Math.min(3,plates.length),w=columns*250+50,rows=Math.ceil(plates.length/columns),captions=plates.map(p=>caption(p.title)), rowHeights=Array.from({length:rows},(_,i)=>319+23*(Math.max(...captions.slice(i*columns,(i+1)*columns).map(c=>c.length))-1)), h=rowHeights.reduce((total,v)=>total+v,118);
    const cells=plates.map((p,i)=>{
      const x=25+(i%columns)*250,y=85+rowHeights.slice(0,Math.floor(i/columns)).reduce((total,v)=>total+v,0);
      return `<g transform="translate(${x} ${y})"><path d="M0 0H232" stroke="#999681"/><text x="4" y="20" font-family="monospace" font-size="11">PLATE ${String(i+1).padStart(2,"0")}</text><g transform="translate(23 35) scale(1.85)">${drawing(p,`roll-${i}`)}</g>${captions[i].join("")}</g>`;
    });
    return `<svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="${h}" viewBox="0 0 ${w} ${h}"><title>Blazon Block · Roll of arms</title><metadata id="blazon-source" data-format="blazon-block-1">${esc(source).replace(/\r/g,"&#13;")}</metadata><rect width="100%" height="100%" fill="#f4eddb"/><g fill="#253d34"><text x="25" y="51" font-family="Georgia,serif" font-size="35">Roll of arms</text><text x="${columns===1?25:w-25}" y="${columns===1?70:50}" text-anchor="${columns===1?"start":"end"}" font-family="monospace" font-size="10">BLAZON BLOCK</text>${cells.join("")}</g></svg>\n`;
  }
  return {parse,shield,atlas,inks,Diagnostic};
})();
if(typeof module!=="undefined")module.exports=Blazon;
