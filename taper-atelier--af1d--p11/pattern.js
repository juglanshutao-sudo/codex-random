// Geometry in millimetres. Shared by the browser workbench and the Node CLI.
(function (root, factory) {
  const api = factory();
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else root.Taper = api;
})(globalThis, function () {
  "use strict";
  const TAU = 2 * Math.PI;
  const PAGE = { w: 210, h: 297, plotW: 184, plotH: 210 };
  const fmt = x => Number(x.toFixed(6));
  const xy = p => p.map(fmt).join(" ");
  const esc = s => String(s).replace(/[&<>"']/g, c =>
    ({"&":"&amp;", "<":"&lt;", ">":"&gt;", '"':"&quot;", "'":"&apos;"}[c]));
  const example = { version: 1, name: "Bell lantern", stations: [[0,30],[36,64],[54,64],[88,46]], tab: 6 };
  function validate(input) {
    if (!input || input.version !== 1) throw Error("Choose a version 1 profile.");
    if (typeof input.name !== "string" || !input.name.trim() || input.name.trim().length > 36)
      throw Error("Use a project name of 1 to 36 characters.");
    if (/[\u0000-\u001f\u007f]/.test(input.name)) throw Error("Use a single-line project name.");
    if (!Array.isArray(input.stations) || input.stations.length < 2 || input.stations.length > 12)
      throw Error("Enter 2 to 12 stations, one pair per line.");
    if (!Number.isFinite(input.tab) || input.tab < 2 || input.tab > 20)
      throw Error("Seam overlap must be 2 to 20 mm.");
    const stations = input.stations.map((row, i) => {
      if (!Array.isArray(row) || row.length !== 2 || !row.every(Number.isFinite))
        throw Error("Station " + (i+1) + " needs a height and radius in mm.");
      const [z, r] = row;
      if ((!i && z !== 0) || (i && z - input.stations[i-1][0] < 1) || z > 4000)
        throw Error("Start at 0 mm. Leave at least 1 mm between stations, up to 4000 mm.");
      if (r < 2 || r > 1000) throw Error("Radii must be between 2 and 1000 mm.");
      return [z, r];
    });
    return { version: 1, name: input.name.trim(), stations, tab: input.tab };
  }

  function makeBand(a, b, copies, tab) {
    const [z0, r0] = a, [z1, r1] = b;
    const h = z1-z0, delta = Math.abs(r1-r0), slant = Math.hypot(delta, h);
    const angle = TAU * delta / slant / copies;
    const sign = r1 >= r0 ? 1 : -1;
    const circumference = r => TAU * r / copies;
    function point(bottom, t) {
      const r = bottom ? r1 : r0;
      if (!delta) return [circumference(r) * (t-0.5), bottom ? h : 0];
      const theta = (t-0.5)*angle;
      const radius = r * slant / delta;
      const offset = r === Math.min(r0, r1) ? 0 : slant;
      return [radius * Math.sin(theta), sign * (offset-2*radius*Math.sin(theta/2)**2)];
    }
    // For well-conditioned arcs use native SVG circles. At sub-micron sag the chord
    // has negligible error and avoids renderer precision loss at astronomical radius.
    function arc(bottom, forward) {
      const end = point(bottom, forward ? 1 : 0);
      const r = bottom ? r1 : r0;
      const radius = delta ? r * slant / delta : 0;
      const sag = 2*radius*Math.sin(angle/4)**2;
      if (!radius || sag < 0.001) return "L " + xy(end);
      if (angle < 0.02) {
        // Near a cylinder, native endpoint arcs lose precision locating a distant
        // center. A tangent cubic stays close to the panel's local coordinates.
        const start = point(bottom, forward ? 0 : 1);
        const from = (forward ? -1 : 1) * angle / 2;
        const handle = (forward ? 1 : -1) * radius * (4/3) * Math.tan(angle/4);
        const c1 = [start[0]+handle*Math.cos(from), start[1]-sign*handle*Math.sin(from)];
        const c2 = [end[0]-handle*Math.cos(-from), end[1]+sign*handle*Math.sin(-from)];
        return "C " + xy(c1) + " " + xy(c2) + " " + xy(end);
      }
      const sweep = (sign < 0) === forward ? 1 : 0;
      return "A " + fmt(radius) + " " + fmt(radius) + " 0 0 " + sweep + " " + xy(end);
    }
    const tl=point(false,0), tr=point(false,1), br=point(true,1), bl=point(true,0);
    const dx=(br[0]-tr[0])/slant, dy=(br[1]-tr[1])/slant;
    const bevel = Math.min(slant/4, tab*0.55);
    const upperTip=[tr[0]+dx*bevel+dy*tab,tr[1]+dy*bevel-dx*tab];
    const lowerTip=[br[0]-dx*bevel+dy*tab,br[1]-dy*bevel-dx*tab];
    const points=[tl,tr,br,bl,point(false,.5),point(true,.5),upperTip,lowerTip];
    const xs=points.map(p=>p[0]), ys=points.map(p=>p[1]);
    const minX=Math.min(...xs), minY=Math.min(...ys);
    const w=Math.max(...xs)-minX, height=Math.max(...ys)-minY;
    const cut = ["M",xy(tl),arc(false,true),"L",xy(upperTip),"L",xy(lowerTip),"L",xy(br),arc(true,false),"Z"].join(" ");
    return { r0,r1,h,slant,angle,copies,tab,w,height,minX,minY,point,cut,
      seam:"M "+xy(tr)+" L "+xy(br), kind:delta ? "Frustum" : "Cylinder",
      upper: circumference(r0), lower: circumference(r1) };
  }
  function develop(input) {
    const profile=validate(input);
    for (let copies=1;copies<=128;copies++) {
      const bands=profile.stations.slice(1).map((b,i)=>makeBand(profile.stations[i],b,copies,profile.tab));
      if (bands.every(b=>b.angle<=Math.PI && b.w<=PAGE.plotW && b.height<=PAGE.plotH)) {
        const narrow = bands.findIndex(b=>profile.tab >= Math.min(b.upper,b.lower));
        if (narrow >= 0) {
          const limit = Math.min(bands[narrow].upper,bands[narrow].lower);
          const detail = limit > 2 ? "Reduce the overlap below " + fmt(limit) + " mm or enlarge the narrow ring."
            : "Enlarge the narrow ring or reduce the largest radius so fewer panels are needed.";
          throw Error("Band " + (narrow+1) + " has only " + fmt(limit) + " mm of rim per panel at " +
            copies + " copies. " + detail);
        }
        return {profile,bands,copies};
      }
    }
    throw Error("These bands do not fit A4. Insert a station along each long slope to shorten the pieces.");
  }
  function rule(x1,y1,x2,y2,extra="") {
    return '<line x1="'+fmt(x1)+'" y1="'+fmt(y1)+'" x2="'+fmt(x2)+'" y2="'+fmt(y2)+'" '+extra+'/>';
  }
  function label(x,y,s,size=3,color="#272322",attrs="") {
    return '<text x="'+fmt(x)+'" y="'+fmt(y)+'" fill="'+color+'" font-size="'+size+'" '+attrs+'>'+esc(s)+'</text>';
  }
  function sheet(result, index) {
    const b=result.bands[index], title=result.profile.name;
    const tx=(PAGE.w-b.w)/2-b.minX, ty=49+(PAGE.plotH-b.height)/2-b.minY;
    let ticks="";
    for (const t of [.25,.5,.75]) {
      const top=b.point(false,t), bot=b.point(true,t);
      const length=Math.min(t===.5?3.8:2.3,b.slant*.23);
      for (const [start,end] of [[top,bot],[bot,top]]) {
        ticks+=rule(...start,start[0]+(end[0]-start[0])*length/b.slant,
          start[1]+(end[1]-start[1])*length/b.slant,'class="register"');
      }
    }
    const number=String(index+1).padStart(2,"0");
    const classStyle='<style>text{font-family:Arial,sans-serif}.cut,.align,.register{fill:none;stroke:#292321;stroke-width:.32;stroke-linejoin:round}.align{stroke-dasharray:2 1;stroke:#8c333e}.register{stroke:#8c333e;stroke-width:.4}</style>';
    return '<svg xmlns="http://www.w3.org/2000/svg" width="210mm" height="297mm" viewBox="0 0 210 297" role="img" aria-label="'+esc(title)+' cutting sheet '+number+'"><title>'+esc(title)+' · Band '+number+'</title>'+classStyle+
      '<rect width="210" height="297" fill="white"/>'+
      label(12,16,"TAPER ATELIER   /   PATTERN ROOM",3,"#873743",'letter-spacing=".65"')+
      label(198,16,"A4   /   1:1",3,"#4d4846",'text-anchor="end"')+
      rule(12,21,198,21,'stroke="#9b9187" stroke-width=".25"')+
      label(12,32,title,Math.min(6,148/Array.from(title).length))+label(198,31,"BAND "+number+" / "+String(result.bands.length).padStart(2,"0"),3.5,"#873743",'text-anchor="end"')+
      label(12,40,b.kind+"   ·   Cut "+b.copies+" identical   ·   Printed face inside",3.5)+
      '<g transform="translate('+fmt(tx)+' '+fmt(ty)+')"><path id="outline" class="cut" d="'+b.cut+'"/><path class="align" d="'+b.seam+'"/>'+ticks+'</g>'+
      label(12,263,"Upper rim "+fmt(b.r0)+" mm radius   /   Lower rim "+fmt(b.r1)+" mm radius",3.1)+
      label(12,269,"Solid outline: cut. Dashed: overlap to line. Edge ticks: match; leave intact.",3)+
      rule(12,274,198,274,'stroke="#9b9187" stroke-width=".25"')+
      '<g id="witness" fill="none" stroke="#292321" stroke-width=".35">'+rule(12,286,62,286)+rule(12,276,12,286)+rule(11,276,13,276)+rule(62,284.5,62,287.5)+'</g>'+
      label(68,287,"50 × 10 mm scale check",3)+label(198,287,"PRINT AT 100%",3,"#873743",'text-anchor="end"')+'</svg>';
  }
  // A narrow removable strip can be wrapped round the actual frame before cutting.
  // Use an integer multiple of the panel count so seams remain useful witness marks.
  function fitGauges(result) {
    const stations=result.profile.stations;
    const widest=Math.max(...stations.map(([,r])=>TAU*r/result.copies));
    const copies=result.copies*Math.ceil(widest/177);
    const strips=stations.map(([z,r])=>{
      const length=TAU*r/copies;
      return {z,r,length,lap:Math.min(5,length/3)};
    });
    return {copies,strips};
  }
  function gaugeSheet(result) {
    const {copies,strips}=fitGauges(result);
    const claret="#873743";
    const lines=strips.map(({z,r,length,lap},i)=>{
      const x=14,y=55+i*17.4;
      const net=x+length;
      const caption="R"+String(i+1).padStart(2,"0")+"   ·   height "+fmt(z)+" mm   ·   radius "+fmt(r)+
        " mm   ·   ring "+(TAU*r).toFixed(2)+" mm";
      const rect='<rect x="'+x+'" y="'+y+'" width="'+fmt(length+lap)+'" height="7" fill="none" stroke="#292321" stroke-width=".32"/>';
      const seam=rule(net,y,net,y+7,'stroke="'+claret+'" stroke-width=".35" stroke-dasharray="1 .7"');
      const ticks=[.25,.5,.75].map(f=>rule(x+length*f,y,x+length*f,y+(f===.5?2:1),
        'stroke="#292321" stroke-width=".3"')).join("");
      return label(x,y-2,caption,2.9)+rect+seam+ticks;
    });
    return '<svg xmlns="http://www.w3.org/2000/svg" width="210mm" height="297mm" viewBox="0 0 210 297" role="img" aria-label="Ring fit gauges">'+
      '<title>'+esc(result.profile.name)+' · Ring fit gauges</title><rect width="210" height="297" fill="white"/><g font-family="Arial,sans-serif">'+
      label(14,16,"TAPER ATELIER   /   RING FIT GAUGES",3,claret,'letter-spacing=".6"')+
      label(196,16,"A4  /  1:1",3,claret,'text-anchor="end"')+rule(14,20,196,20,'stroke="#9b9187" stroke-width=".25"')+
      label(14,31,result.profile.name,Math.min(6,176/Array.from(result.profile.name).length))+
      label(14,39,"Use "+copies+" strips per ring. Print at 100%. Cut the rows for the rings you want to check.",3.1)+
      label(14,44,"Lap each plain end to the dashed line. Tape and dry-fit the closed loop around the rim.",3.1)+
      lines.join("")+rule(14,268,196,268,'stroke="#9b9187" stroke-width=".25"')+
      label(14,275,"A loose or tight loop calls for remeasuring that station before cutting the shade panels.",3)+
      '<g fill="none" stroke="#292321" stroke-width=".35">'+rule(14,288,64,288)+rule(14,278,14,288)+rule(13,278,15,278)+rule(64,286.5,64,289.5)+'</g>'+
      label(70,289,"50 × 10 mm scale check",3)+'</g></svg>';
  }
  function schedule(result) {
    const {profile,bands,copies}=result;
    const rows=bands.map((b,i)=>[i+1,b.kind,profile.stations[i][0],profile.stations[i+1][0],
      fmt(b.upper),fmt(b.lower),fmt(b.slant),copies].join(" | "));
    return ["# "+profile.name,"","A4 · Actual size / 100% · Millimetres",
      "","Band | Shape | From height | To height | Upper rim per piece | Lower rim per piece | Slant | Cut quantity",
      "--- | --- | --- | --- | --- | --- | --- | ---",...rows,"",
      "1. Print each band sheet "+copies+" time(s) at actual size. Measure the 50 × 10 mm witness on every sheet.",
      "2. Before cutting, mark the upper edge on the printed face (the edge toward the page title). Keep the printed face inside.",
      "3. Cut only the outside line. Curve the pieces gently. Lap the plain side of the next piece over the tab up to its dashed alignment line. Close each ring. Keep the overlap smooth.",
      "4. Stack rings in numerical order. Align side seams and all three rim ticks on each panel. Butt the rims together; bridge them inside with short paper-tape strips.",
      "5. Dry-fit the shell before bonding. Open ends have no caps or rolled-rim allowance.",""].join("\n");
  }
  function printBook(result) {
    const pages=result.bands.flatMap((b,i)=>Array.from({length:result.copies},()=>sheet(result,i)));
    return '<!doctype html><html lang="en"><meta charset="utf-8"><title>'+esc(result.profile.name)+' · Print set</title><style>@page{size:A4 portrait;margin:0}*{box-sizing:border-box}body{margin:0;background:#ddd}svg{display:block;width:210mm;height:297mm;background:white;break-after:page}svg:last-child{break-after:auto}</style>'+pages.join("")+'</html>';
  }
  return {example,validate,develop,makeBand,sheet,fitGauges,gaugeSheet,schedule,printBook,esc};
});
