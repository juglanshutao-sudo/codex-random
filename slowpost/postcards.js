/* Original relief-print landscapes for the Slowpost station. */
(() => {
  'use strict';
  const W = 800, H = 640;
  const cache = [];
  const TAU = Math.PI * 2;
  const mix = (a, b, t) => a + (b - a) * t;
  const between = (a, b, t) => [mix(a[0], b[0], t), mix(a[1], b[1], t)];
  function seed(value) {
    return () => {
      value = (Math.imul(1664525, value) + 1013904223) >>> 0;
      return value / 4294967296;
    };
  }
  function polygon(g, points, ink) {
    g.fillStyle = ink;
    g.beginPath();
    for (let i = 0; i < points.length; i++) {
      if (i === 0) g.moveTo(...points[i]); else g.lineTo(...points[i]);
    }
    g.closePath(); g.fill();
  }
  function line(g, points, ink, weight = 1) {
    g.strokeStyle = ink; g.lineWidth = weight; g.beginPath();
    for (let i = 0; i < points.length; i++) {
      if (i === 0) g.moveTo(...points[i]); else g.lineTo(...points[i]);
    }
    g.stroke();
  }
  function circle(g, x, y, r, color) {
    g.fillStyle = color; g.beginPath(); g.arc(x, y, r, 0, TAU); g.fill();
  }
  function along(points, t) {
    const k = Math.max(0, Math.min(points.length-1.000001, t*(points.length-1)));
    const j = Math.floor(k);
    return between(points[j], points[j+1], k-j);
  }
  function surface(points, x) {
    let i = 1;
    while (i < points.length-1 && points[i][0] < x) i++;
    return mix(points[i-1][1], points[i][1], (x-points[i-1][0])/(points[i][0]-points[i-1][0]));
  }
  function mountain(g, points, color) {
    polygon(g, points.concat([[points.at(-1)[0], H+8], [points[0][0], H+8]]), color);
  }
  function rough(verts, r, amplitude, spacing) {
    const pts = [verts[0]];
    for (let i=1; i<verts.length; i++) {
      const a=verts[i-1], b=verts[i], count=Math.max(1,Math.floor(Math.hypot(b[0]-a[0],b[1]-a[1])/spacing));
      for (let j=1; j<count; j++) {
        const p=between(a,b,j/count);
        p[1]+=(r()-.5)*amplitude; pts.push(p);
      }
      pts.push(b);
    }
    return pts;
  }
  function scratches(g, r, count, colors, area = [0,0,W,H]) {
    for (let i=0;i<count;i++) {
      const [x,y]=[area[0]+r()*area[2],area[1]+r()*area[3]];
      const len=.45+r()**3*4, h=.27+r()*.68;
      polygon(g,[[x,y],[x+len*.62,y-h*.27],[x+len,y+h*.08],[x+len*.32,y+h]],colors[i%colors.length]);
    }
  }
  function cloud(g, r, x,y,w,h,ink) {
    // Several ink cuts describe each long, low bank of cloud.
    for (let i=0;i<32;i++) {
      const yy=r(), left=r()*.3, right=.6+r()*.4;
      const offset=Math.sin(yy*5.1)*w*.13;
      const xx=x+left*w+offset+(1-Math.sin(yy*Math.PI))*.15*w;
      const len=(right-left)*w*(.44+.53*Math.sin(yy*Math.PI));
      const points=[];
      for(let j=0;j<=8;j++) points.push([xx+len*j/8,y+yy*h+Math.sin(j*.7+i*.61)*.46]);
      line(g,points,ink,.42+r()*.6);
    }
  }
  function pine(g,r,x,y,h,ink,light) {
    const lean=(r()-.5)*h*.09, width=h*(.13+r()*.072), crown=[];
    const tiers=12+Math.floor(r()*5);
    const center=t=>x+lean*(1-t);
    for(let side of [-1,1]) {
      const edge=[[x+lean,y-h]];
      for(let j=1;j<=tiers;j++) {
        const t=(j+(r()-.5)*.28)/(tiers+1), yy=y-h+t*h*.9;
        const span=width*(.04+Math.pow(t,.8))*(.7+r()*.31);
        edge.push([center(t)+side*span*.39,yy-h*.04],[center(t)+side*span*.72,yy+h*.009],
          [center(t)+side*span,yy+h*(.032+r()*.035)],[center(t)+side*span*.39,yy+h*.028]);
      }
      edge.push([x+side*h*.010,y]);
      if(side===-1) crown.push(...edge); else crown.push(...edge.reverse());
    }
    polygon(g,crown,ink);
    if(light && h>45) {
      for(let j=0;j<Math.floor(h/10);j++) {
        const t=.12+r()*.7, yy=y-h+t*h*.89, span=width*t;
        line(g,[[center(t)-span*.72,yy+h*.022],[center(t)-span*.36,yy],[center(t)-span*.23,yy-h*.006]],light,.52+r()*.75);
      }
    }
  }
  const alpinePaper='#e6dcb8';
  function alpine(g,r) {
    const ink='#203e35', shade='#335144', jade='#617860', sage='#8c9b79', chalk='#ded8b5';
    g.fillStyle=alpinePaper; g.fillRect(0,0,W,H);
    cloud(g,r,-63,66,251,13,'#bcb99a'); cloud(g,r,39,94,155,8,'#c8c3a3');
    circle(g,597,134,70,'#e45b32');
    g.save();g.beginPath();g.arc(597,134,70,0,TAU);g.clip();
    scratches(g,r,350,['#db552f','#f07d46','#eac28a'],[527,64,140,140]);g.restore();
    cloud(g,r,640,157,207,11,'#c2bda0'); cloud(g,r,487,222,183,8,'#c0bea0');
    const horizon=rough([[-15,292],[30,275],[76,280],[130,261],[163,269],[220,232],[287,273],[351,236],[416,260],[468,221],[512,243],[565,231],[597,247],[634,224],[669,232],[721,192],[742,205],[765,181],[822,155]],r,5,7);
    mountain(g,horizon,'#b3b596');
    const distant=rough([[-16,349],[50,323],[115,306],[190,316],[260,279],[359,327],[407,290],[470,304],[518,283],[565,293],[602,267],[623,274],[672,242],[703,257],[744,214],[764,228],[818,201]],r,5.5,6);
    mountain(g,distant,'#92a085');
    for(let i=0;i<100;i++) {
      const x=435+r()*398, y=surface(distant,x), d=5+r()*34;
      line(g,[[x,y+2],[x-d*.54,y+d*.67],[x-d,y+d*.99]],'#aab095',.6+r());
    }
    // Ridges and ravines. Each pair of adjacent profiles defines one engraved rock face.
    const profiles=[
      [[-60,284],[-52,346],[-72,394],[-96,474],[-104,517]],
      [[-4,260],[-18,299],[-44,356],[-39,419],[-62,544]],
      [[54,225],[45,264],[9,318],[-11,366],[-16,527]],
      [[78,229],[69,268],[31,323],[33,382],[12,505]],
      [[136,176],[122,224],[84,281],[69,340],[29,499]],
      [[148,183],[149,215],[114,277],[116,338],[62,502]],
      [[171,169],[177,209],[157,252],[145,322],[108,517]],
      [[185,187],[193,226],[171,274],[181,318],[143,533]],
      [[209,178],[202,217],[189,247],[203,315],[188,508]],
      [[258,128],[241,181],[222,228],[223,301],[221,488]],
      [[273,138],[269,190],[239,237],[244,290],[267,485]],
      [[291,128],[286,165],[270,208],[265,278],[298,473]],
      [[305,146],[307,170],[287,223],[293,289],[330,478]],
      [[324,119],[319,160],[310,216],[326,265],[365,475]],
      [[358,89],[346,146],[316,197],[344,278],[405,479]],
      [[376,103],[379,139],[352,192],[390,264],[436,474]],
      [[389,127],[398,159],[377,202],[416,254],[473,476]],
      [[412,141],[421,173],[406,213],[439,265],[508,475]],
      [[422,168],[435,181],[437,208],[468,252],[539,467]],
      [[445,182],[458,202],[464,226],[496,263],[576,449]],
      [[459,187],[470,203],[475,220],[504,253],[595,442]],
      [[484,215],[493,225],[510,251],[546,277],[635,433]],
      [[500,210],[523,235],[538,252],[562,271],[665,415]],
      [[526,230],[546,246],[569,268],[597,281],[701,397]],
      [[558,250],[580,262],[625,282],[646,292],[755,369]],
      [[579,261],[601,274],[644,282],[676,298],[797,351]],
      [[615,269],[646,280],[678,291],[736,308],[845,344]]
    ];
    // A few wide light planes alternate with compressed dark rock folds.
    const tones=[jade,shade,'#8e9a7c',sage,ink,'#637b66',shade,'#435f4e','#94a084',ink,'#71846d',shade,'#778a71','#a1aa8b','#2f503f','#72876e','#375744','#4d6a56','#3c5b49','#75876d','#536e59','#345641','#71846b','#516f59','#6e8168','#455f50'];
    const planes=profiles.map(p=>{
      const result=[];
      for(let n=0;n<4;n++){
        if(n===0) result.push(p[0]);
        const a=p[n],b=p[n+1];
        for(let j=1;j<=6;j++){
          const point=between(a,b,j/6);
          if(j<6) {point[0]+=(r()-.5)*(n===0?4:7);point[1]+=(r()-.5)*2.3;}
          result.push(point);
        }
      }
      return result;
    });
    // The dark underprint fills the minute seams between plates.
    mountain(g,profiles.map(p=>p[0]),shade);
    for(let i=0;i<planes.length-1;i++) {
      const a=planes[i], b=planes[i+1], top=rough([a[0],b[0]],r,3.4,3.6);
      polygon(g,[...top,...b.slice(1),...a.slice().reverse()],tones[i]);
      const bright=[2,3,5,8,10,12,13,15,19].includes(i);
      const dark=[1,4,9,11,14,16,18,21,25].includes(i);
      const at=(u,t)=>{
        const p=between(along(a,t),along(b,t),u);
        p[0]+=Math.sin(u*Math.PI)*Math.sin(t*12+i*.75)*3.5;
        return p;
      };
      const breadth=(Math.abs(a[0][0]-b[0][0])+Math.abs(a[20][0]-b[20][0]))/2;
      // Tilted shelves interrupt the vertical folds. Paired cut edges give the
      // granite its abrupt changes of plane, especially below the hanging snow.
      const shelves=6+Math.floor(r()*5);
      for(let j=0;j<shelves;j++) {
        const t=.085+j*.072+r()*.038,u=.02+r()*.14,v=.76+r()*.22;
        const depth=.008+r()**2*.062, rise=.033+r()*.035;
        const cuts=[at(u,t),at(u+.13,t-rise*.22),at((u+v)*.5,t-rise*.36),
          at((u+v)*.55,t-rise*.55),at(v,t-rise),at(v-.12,t-rise+depth*.4),
          at((u+v)*.56,t-rise*.49+depth),at(u+.16,t+depth*.62)];
        polygon(g,cuts,bright?(r()>.41?'#9aa68a':'#657e67'):(dark?'#44624d':'#6c8369'));
      }
      const rows=Math.floor(breadth*.83)+5;
      for(let j=0;j<rows;j++){
        const u=(j+.25+r()*.4)/rows;
        let start=.004+r()**2*.09;
        const end=.4+r()*.58, direction=r()>.5?1:-1;
        while(start<end) {
          const span=Math.min(end-start,.019+r()**1.85*.19), points=[];
          const steps=Math.max(3,Math.ceil(span*100));
          for(let k=0;k<=steps;k++){
            const t=start+span*k/steps, uu=Math.min(.994,Math.max(.006,u+Math.sin(t*16+i+u*3)*.028));
            const p=at(uu,t); p[0]+=(r()-.5)*.8; points.push(p);
          }
          const color=bright?(r()>.32?chalk:shade):(dark?(r()>.58?'#8b9b7d':'#57745e'):(r()>.32?'#aeba96':'#405f4e'));
          const width=bright?.66+r()**2*2.25:.54+r()**2*1.65;
          // A pointed gouge, widening on the turn of the rock.
          const back=points.map((p,k)=>[p[0]+direction*Math.sin(Math.PI*k/steps)*width,p[1]]).reverse();
          polygon(g,points.concat(back),color);
          start+=span+.006+r()**2*.052;
        }
      }
      // Converging oblique cuts map loose stone at the base of the face.
      const hatches=Math.ceil(breadth*7);
      for(let k=0;k<hatches;k++){
        const u=r(),t=.29+r()*.70, extent=.008+r()**2*.05;
        const drift=(.12+.2*r())*(i%3===0?-1:1);
        const uu=Math.min(1,Math.max(0,u+drift)),end=Math.min(.999,t+extent);
        const start=at(u,t), target=at(uu,end);
        const mid=between(start,target,.52);
        mid[0]+=(r()-.45)*2.8;
        const edge=.45+r()**2*1.65;
        polygon(g,[start,mid,target,[mid[0]+edge,mid[1]-.3]],
          bright?(r()>.44?'#c0c7a5':'#6b826a'):(r()>.39?'#7d9479':'#355740'));
      }
      if(bright) {
        // Wind-scoured upper ledges and tapering, irregular tongues of snow.
        const cap=[...top];
        const count=Math.max(7,Math.round(breadth*.53));
        for(let j=count;j>=0;j--){
          const u=j/count, drape=(Math.sin(u*10+i)*.5+.5)*.04 + (r()**2)*.095;
          cap.push(at(u,.008+drape*(i===13?1.8:1)));
        }
        polygon(g,cap,'#dedcb9');
      }
      // Fine seams follow the joints between independently tilted rock shelves.
      for(let j=0;j<32;j++){
        const t=.12+r()*.73,u=r()*.53,v=Math.min(1,u+.14+r()**2*.52),depth=(v-u)*(.03+r()*.035);
        const a=at(u,t),b=at(v,t-depth),c=at(u+(v-u)*.55,t-depth*.61);
        line(g,[a,c,[c[0]+1.6,c[1]-.4],b],bright?(r()>.55?'#c3c8a7':'#768972'):(r()>.71?'#9ba98a':'#57725b'),.51+r()*.84);
      }
      // Short cross-fractures break the long direction of the stone.
      for(let j=0;j<18;j++){
        const t=.1+r()*.6,u=r()*.68;
        line(g,[at(u,t),at(u+.09,t+.002),at(u+.13,t-.002),at(u+.2,t+.002)],dark?'#344e3e':'#687c64',.45+r()*.75);
      }
    }
    // Two overlapping broken spurs conceal the foot of the high rock wall.
    // Their scree is engraved across the fall line, in short slanting shards.
    function spur(ridge,base,shadow,light) {
      const top=rough(ridge,r,5.3,4.6);
      const shape=top.concat([[top.at(-1)[0],483],[top[0][0],483]]);
      polygon(g,shape,base);
      let j=1;
      for(;j<ridge.length-1;j++) {
        const [x,y]=ridge[j], [xx,yy]=ridge[j+1], width=xx-x;
        if(j%3!==1) {
          const tip=[x+width*.22+24,Math.min(483,y+67+r()*52)];
          polygon(g,rough([[x,y+1],[xx,yy+1],[xx+width*.14,yy+14],tip,[x+width*.31,y+42]],r,2.2,6),shadow);
        }
      }
      for(let k=0;k<1900;k++){
        const x=ridge[0][0]+r()*(ridge.at(-1)[0]-ridge[0][0]),y=surface(top,x)+r()**1.4*137;
        if(y>481)continue;
        const length=2+r()**2*16,dx=length*(.48+.4*Math.sin(x/41));
        line(g,[[x,y],[x+dx*.5-1,y+length*.49],[x+dx,y+length]],r()>.42?light:shadow,.36+r()**2*.98);
      }
    }
    spur([[-25,338],[14,336],[31,315],[54,311],[73,276],[86,274],[99,290],[109,286],[132,317],[151,325],[160,319],[179,340],[200,350],[223,371],[247,379],[272,399],[307,409],[352,441]],'#66816a','#476750','#9ba98a');
    spur([[-35,341],[-5,335],[11,347],[28,345],[49,360],[65,357],[91,375],[114,374],[145,393],[171,388],[191,399],[217,403],[250,424],[302,448]],'#486a54','#345540','#80967a');
    const foot=rough([[-20,430],[51,404],[118,415],[181,406],[235,426],[306,430],[389,408],[449,413],[522,375],[573,364],[632,338],[725,322],[815,291]],r,6,7);
    mountain(g,foot,'#879a7f');
    for(let x=-5;x<810;x+=2+r()*3)pine(g,r,x,surface(foot,x)+2,2.5+r()*5,'#879a7f');
    for(let j=0;j<600;j++){
      const x=r()*836-18,y=surface(foot,x)+1+r()**1.6*30,d=3+r()**2*26;
      line(g,[[x,y],[x+d*.49,y-1],[x+d,y-1.3]],r()>.45?'#a8b397':'#7b9278',.47+r()*.65);
    }
    const rear=rough([[-20,459],[49,443],[113,453],[187,448],[251,454],[319,454],[388,433],[454,438],[516,405],[586,386],[650,360],[714,348],[818,309]],r,5,5);
    mountain(g,rear,'#748c72');
    // Fine horizontal bands leave a layer of pale valley mist between wooded slopes.
    for(let i=0;i<165;i++){
      const x=r()*850-25, yy=surface(rear,x)+r()*30, len=6+r()**2*62;
      line(g,[[x,yy],[x+len*.57,yy-.4],[x+len,yy-.8]],'#9baa8e',.45+r()*.85);
    }
    const banks=[
      {pts:[[-20,462],[35,454],[112,459],[180,462],[240,474],[302,463],[359,477],[416,467],[483,453],[542,426],[610,420],[671,383],[737,374],[818,345]],base:'#607e67',light:'#8d9f81',size:6},
      {pts:[[-20,430],[51,437],[115,445],[173,466],[217,471],[283,493],[353,492],[410,504],[483,489],[547,474],[624,457],[691,423],[763,405],[820,398]],base:'#496b55',light:'#799178',size:10},
      {pts:[[-20,386],[37,402],[110,423],[166,445],[223,455],[301,491],[366,510],[438,525],[510,524],[570,504],[644,477],[709,469],[779,433],[820,421]],base:'#345744',light:'#68836b',size:15}
    ];
    for(const b of banks){
      const top=rough(b.pts,r,5,7);mountain(g,top,b.base);
      for(let x=-5;x<810;x+=2+r()*3) {
        const yy=surface(top,x)+2;pine(g,r,x,yy,b.size*(.4+r()*.65),b.base);
      }
      for(let i=0;i<320;i++) {
        const x=r()*820-10,yy=surface(top,x)+4+r()**1.4*45,len=2+r()**2*18;
        line(g,[[x,yy],[x+len*.53,yy+.9],[x+len,yy+1.4]],b.light,.45+r()*.72);
      }
    }
    const near=rough([[-20,500],[36,488],[84,503],[139,506],[194,524],[238,529],[299,552],[354,554],[411,570],[471,566],[535,576],[593,560],[658,563],[727,538],[819,520]],r,7,8);
    mountain(g,near,'#244837');
    for(let x=-10;x<825;x+=4+r()*5) pine(g,r,x,surface(near,x)+3,10+r()**2*45,'#244837');
    for(let j=0;j<590;j++){
      const x=r()*836-18,y=surface(near,x)+3+r()*80,d=1+r()**2*13;
      line(g,[[x,y],[x+d*.45,y-.6],[x+d,y+.1]],'#4b6a50',.48+r()*.76);
    }
    const front=rough([[-20,522],[50,536],[111,536],[178,569],[246,578],[312,600],[375,601],[429,615],[487,613],[542,629],[615,610],[684,601],[761,573],[819,560]],r,6,8);
    mountain(g,front,'#183c2f');
    for(let x=-8;x<815;x+=5+r()*10) {
      const h=(13+r()**2*49)+(Math.max(0,1-x/250)+Math.max(0,(x-650)/160))*32;
      pine(g,r,x,surface(front,x)+4,h,'#183c2f','#516c53');
    }
    pine(g,r,46,552,140,'#183b2e','#668267');pine(g,r,69,556,97,'#1b3c30','#627a5f');
    pine(g,r,765,592,119,'#183b2e','#62785c');
    for(let i=0;i<560;i++){
      const x=r()*830-15,yy=surface(front,x)+6+r()*83,len=1+r()**3*16;
      line(g,[[x,yy],[x+len*.4,yy-.45],[x+len,yy+.55]],'#395842',.5+r()*.75);
    }
  }
  function sea(g,r) {
    const paper='#e6daaf',dark='#203c49',blue='#476675', wave='#afc0af',red='#bf4a32';
    g.fillStyle=paper;g.fillRect(0,0,W,H);
    circle(g,161,137,52,'#d6714a');
    cloud(g,r,44,137,187,8,'#cbc29d');cloud(g,r,252,93,215,13,'#c2b996');cloud(g,r,599,152,203,9,'#bdb79a');
    function gull(x,y,sz) {
      g.strokeStyle=dark;g.lineWidth=sz*.095;g.beginPath();g.moveTo(x-sz,y-sz*.22);
      g.quadraticCurveTo(x-sz*.48,y-sz*.32,x,y+sz*.15);g.quadraticCurveTo(x+sz*.52,y-sz*.41,x+sz,y-sz*.33);g.stroke();
    }
    gull(263,162,9);gull(292,157,6);gull(316,181,7);
    const far=rough([[-5,310],[39,298],[78,305],[122,303],[157,307],[213,308],[254,302],[300,307],[340,305],[401,314],[468,308],[534,315],[625,306],[702,313],[746,307],[810,307]],r,3,6);
    mountain(g,far,'#a6a998');
    g.fillStyle='#87a29b';g.fillRect(0,317,W,323);
    // The wave cuts broaden with perspective, with broken crests on their sunward side.
    for(let j=0;j<123;j++) {
      const t=j/122,yy=317+324*t**1.53, amplitude=.36+t*t*8,phase=r()*TAU, wavelength=24+t*32+r()*20;
      let x=-30-r()*30;
      while(x<820) {
        const len=4+r()**1.5*(22+t*96), pts=[];
        for(let k=0;k<13;k++){
          const xx=x+len*k/12;
          pts.push([xx,yy+amplitude*(Math.sin(xx/wavelength+phase)+Math.sin(xx/12+phase)*.11)]);
        }
        const breadth=(.38+r()**2*(1+t*3.7));
        polygon(g,pts.concat(pts.map((p,k)=>[p[0],p[1]+breadth*Math.sin(Math.PI*k/12)]).reverse()),r()>.49?blue:(r()>.45?wave:paper));
        x+=len+2+r()**2*(15+t*12);
      }
    }
    const headland=rough([[-10,379],[29,365],[91,364],[138,359],[189,358],[216,344],[277,340],[308,329],[341,325],[374,308],[413,302],[445,300],[473,289],[512,286],[526,279],[571,283],[596,272],[645,279],[675,281],[709,274],[746,283],[826,271]],r,4.5,5);
    const bottom=rough([[-10,386],[37,375],[101,376],[159,369],[211,372],[253,364],[295,362],[333,354],[379,353],[414,345],[427,352],[449,351],[472,384],[509,396],[537,405],[557,403],[587,431],[632,426],[673,458],[716,460],[744,479],[825,492]],r,6,7);
    polygon(g,headland.concat(bottom.slice().reverse()),'#415a53');
    for(let x=-5;x<814;x+=1+r()*4) {
      const y=surface(headland,x),end=surface(bottom,x), depth=end-y;
      const dx=depth*(.1+.17*Math.sin(x*.049));
      const frac=r()**2*.15, f2=.18+r()*.74;
      const path=[[x,y+frac*depth],[x+dx*.28-2,y+depth*.3],[x+dx*.48+1,y+depth*.47],[x+dx*f2,y+depth*f2]];
      line(g,path,r()>.4?'#99a18a':dark,.5+r()**2*2.1);
    }
    const grass=headland.map(([x,y])=>[x,y+.6]);
    polygon(g,headland.concat(grass.map(([x,y])=>[x+2,y+2.6+r()*3.4]).reverse()),'#738573');
    // Keeper's house and the lantern room use the same two inks as the rocks and the sea.
    polygon(g,[[565,244],[622,242],[623,278],[565,280]],paper);
    polygon(g,[[560,245],[582,224],[630,226],[626,246]],red);
    polygon(g,[[616,244],[630,229],[643,243],[644,278],[617,279]],'#b4b196');
    for(let i=0;i<3;i++) {g.fillStyle=dark;g.fillRect(573+14*i,253,5,9);}
    line(g,[[623,244],[626,236],[632,237]],dark,1.1);
    polygon(g,[[517,284],[529,129],[551,129],[564,284]],paper);
    polygon(g,[[517,284],[521,238],[558,238],[562,279]],red);
    polygon(g,[[525,188],[528,159],[553,159],[556,188]],red);
    polygon(g,[[542,130],[551,129],[564,284],[550,284]],'rgba(52,60,48,.18)');
    line(g,[[517,283],[529,129],[550,129],[564,283]],dark,2.4);
    for(let j=0;j<110;j++){
      const y=132+r()*145, xx=550+(y-130)*.075, len=2+r()*4.4;
      line(g,[[xx-len,y],[xx,y+.4]],'#797e6d',.4+r()*.53);
    }
    for(const yy of [163,205,253]) {g.fillStyle=dark;g.fillRect(537,yy,4.7,9);}
    g.fillStyle=dark;g.fillRect(523,124,34,7);g.fillRect(528,101,24,23);
    g.fillStyle='#eedbb1';g.fillRect(531,104,7,15);g.fillRect(542,104,7,15);
    polygon(g,[[524,101],[528,96],[535,92],[540,86],[545,93],[552,95],[557,101]],red);
    line(g,[[525,102],[554,102]],dark,2.2);line(g,[[540,92],[540,77]],dark,1.9);circle(g,540,80,2.1,dark);
    for(let j=0;j<8;j++)line(g,[[521+5.4*j,115],[521+5.4*j,124]],dark,1.1);
    line(g,[[520,115],[559,115],[559,124],[521,124]],dark,1.3);
    // Low near rocks break up the foreground water, with pale seams and chunks of foam.
    function rock(pts,fill) {
      const rag=rough(pts,r,3,5);polygon(g,rag,fill);
      const tail=pts[0][0],head=pts.at(-2)[0];
      for(let x=tail+3;x<head-3;x+=2+r()*4) {
        const yy=surface(pts.slice(0,-1),x)+1,dy=4+r()*13;
        line(g,[[x,yy],[x-3,yy+dy*.53],[x-2,yy+dy]],'#829080',.5+r());
      }
    }
    rock([[-14,504],[17,488],[43,488],[59,474],[81,479],[94,471],[115,486],[142,488],[159,501],[189,509],[-14,522]],dark);
    rock([[240,473],[256,462],[276,462],[292,467],[309,475],[239,478]],'#4d6461');
    rock([[611,550],[644,537],[659,515],[682,520],[708,501],[750,503],[768,487],[819,492],[818,577]],dark);
    const swells=[[-85,527,348,32],[61,582,326,37],[309,523,251,24],[414,584,256,33],[617,616,302,33],[-72,631,279,30]];
    for(const [x,y,w,h] of swells){
      for(let k=0;k<15;k++){
        const t=k/14,pts=[],center=.43+.15*Math.sin(x*.041);
        for(let j=0;j<49;j++){
          const f=j/48,edge=Math.sin(Math.PI*f),slip=f<center?.027:.011;
          const bend=Math.exp(-((f-center)**2)/slip);
          pts.push([x+f*w+Math.sin(t*2)*bend*h*.3,y+(t*.69-bend*(1-t*.51))*h*edge+Math.sin(f*32+x*.11+t)*1.65*edge]);
        }
        const start=Math.floor(r()**2*10),end=pts.length-Math.floor(r()**2*11);
        line(g,pts.slice(start,end),k<3?paper:(k%4===0?wave:blue), k<2?2.3:.75+r());
      }
    }
  }
  function dish(g, x,y,size,angle,col,highlight) {
    g.save();g.translate(x,y);g.scale(size,size);
    // An equatorial mount with open steel bracing and two concrete footings.
    function beam(a,b,n=1){line(g,[a,b],col,n);}
    polygon(g,[[-50,100],[-31,100],[-27,105],[-52,105]],col);
    polygon(g,[[32,100],[49,100],[54,105],[30,105]],col);
    beam([-39,100],[-7,38],5);beam([42,100],[8,38],5);beam([-31,100],[-4,55],2.3);beam([35,100],[6,52],2.4);
    beam([-35,94],[28,81],2);beam([-26,75],[36,95],2.5);beam([-25,76],[18,66],2);beam([-19,63],[26,78],1.7);
    g.rotate(angle);g.fillStyle=col;g.fillRect(-11,36,22,15);circle(g,0,37,12,col);circle(g,0,37,5,highlight);
    // The mesh spans an ellipse, with separate polar ribs below its rolled lip.
    g.beginPath();g.moveTo(-113,0);g.bezierCurveTo(-67,51,-12,67,23,49);g.bezierCurveTo(62,40,91,20,113,0);g.ellipse(0,0,113,17,0,0,Math.PI,true);g.closePath();g.fillStyle=col;g.fill();
    g.beginPath();g.ellipse(0,0,113,17,0,0,TAU);g.fillStyle=highlight;g.fill();
    g.save();g.clip();
    for(let yy=-16;yy<19;yy+=3.7)beam([-112,yy],[112,yy],.7);
    for(let xx=-117;xx<120;xx+=7)beam([xx-4,-18],[xx+4,18],.63);
    g.restore();
    for(let a=0;a<=Math.PI;a+=Math.PI/19) {
      const xx=113*Math.cos(a), yy=17*Math.sin(a);
      g.beginPath();g.moveTo(xx,yy);g.quadraticCurveTo(xx*.72,36+yy*.65,xx*.15,47+yy*.47);g.strokeStyle=highlight;g.lineWidth=.85;g.stroke();
    }
    for(let j=1;j<5;j++) {
      const f=j/5;
      g.beginPath();g.moveTo(-113*(1-f),40*f);g.quadraticCurveTo(0,40*f+32*(1-f),113*(1-f),40*f);g.lineWidth=.7;g.strokeStyle=highlight;g.stroke();
    }
    g.beginPath();g.ellipse(0,0,113,17,0,0,TAU);g.strokeStyle=col;g.lineWidth=2.1;g.stroke();
    beam([-95,-8],[-15,-77],2.8);beam([100,-5],[-9,-77],2.8);beam([15,15],[-11,-78],2.2);
    line(g,[[-94,-10],[-16,-77]],highlight,.67);line(g,[[-9,-78],[98,-6]],highlight,.69);
    line(g,[[14,12],[-12,-76]],highlight,.55);
    beam([-53,-44],[40,-43],1.15);beam([-49,-44],[-23,-69],.8);
    polygon(g,[[-19,-78],[-16,-85],[-4,-85],[-3,-77],[-11,-72]],col);
    g.restore();
  }
  function night(g,r) {
    const sky='#242f49',warm='#d8cca5',deep='#202e3b';
    g.fillStyle=sky;g.fillRect(0,0,W,H);
    // A broken star river winds across the sky in a sparse lithographic stipple.
    for(let i=0;i<3100;i++){
      const x=r()*W, y=282-x*.25+(r()+r()+r()-1.5)*97;
      if(y>15 && y<370){g.fillStyle=i%4?'#485469':'#647184';g.fillRect(x,y,.39+r()*.9,.42+r()*.62);}
    }
    for(let i=0;i<555;i++){
      const x=r()*W,y=r()*385,sz=.38+r()**4*1.5;circle(g,x,y,sz,r()>.76?warm:'#9cabae');
      if(sz>1.53) {line(g,[[x-3.8,y],[x+3.8,y]],warm,.58);line(g,[[x,y-4.7],[x,y+4.7]],warm,.6);}
    }
    circle(g,645,109,40,warm);
    g.save();g.beginPath();g.arc(645,109,40,0,TAU);g.clip();
    for(let j=0;j<66;j++) {
      const x=606+r()*74,y=71+r()*77,l=3+r()**2*15;
      line(g,[[x,y],[x+l*.57,y-.5],[x+l,y]],'#a9a48d',.4+r()*1.2);
    }
    g.restore();
    const layers=[
      {ridge:[[-10,395],[47,366],[84,356],[111,359],[163,337],[189,342],[230,319],[252,326],[285,298],[303,308],[331,304],[361,331],[400,324],[446,333],[474,318],[512,329],[551,315],[582,325],[629,304],[674,324],[716,299],[756,311],[816,287]],tone:'#687789',cut:'#98a19f'},
      {ridge:[[-10,397],[42,389],[84,381],[133,392],[187,376],[228,384],[278,362],[319,376],[355,370],[412,387],[470,356],[507,360],[546,339],[582,355],[627,342],[678,350],[724,331],[770,340],[816,319]],tone:'#4c6274',cut:'#829093'},
      {ridge:[[-10,407],[37,412],[81,406],[124,421],[169,414],[229,425],[291,400],[360,414],[403,393],[456,406],[515,388],[557,395],[620,375],[658,387],[710,370],[772,381],[816,372]],tone:'#3b5364',cut:'#697e85'}
    ];
    for(const L of layers){
      const top=rough(L.ridge,r,4.4,5);mountain(g,top,L.tone);
      for(let j=0;j<380;j++) {
        const x=r()*838-18,y=surface(top,x)+r()**2*35,dx=4+r()**2*21;
        line(g,[[x,y],[x-dx*.25,y+2],[x-dx*.55,y+4],[x-dx,y+5+r()*3]],L.cut,.45+r()*.72);
      }
    }
    const plain=rough([[-10,431],[76,439],[141,445],[236,442],[307,452],[384,447],[443,451],[523,441],[621,437],[720,428],[816,427]],r,1.7,8);
    mountain(g,plain,'#70807e');
    for(let i=0;i<1900;i++){
      const x=r()*840-20,y=surface(plain,x)+1+r()*203, len=2+r()**3*(10+(y-420)*.24);
      line(g,[[x,y],[x+len*.38,y-.47],[x+len,y+r()*.68]],r()>.55?'#9ca598':'#536970',.46+r()**2*1.3);
    }
    dish(g,692,431,.33,-.32,'#354957','#a3ada0');dish(g,535,445,.54,-.31,deep,'#b4b6a1');
    dish(g,260,380,1.55,-.29,'#1d303e',warm);
    // Small ground-level structures provide scale beneath the receiver.
    polygon(g,[[326,497],[358,493],[386,497],[385,514],[325,514]],'#3b4e56');
    polygon(g,[[329,496],[359,490],[384,493],[388,497]],'#a6ab98');
    line(g,[[345,501],[353,501],[353,508],[345,508],[345,501]],'#93a19a',1.2);
    const fore=rough([[-10,537],[61,541],[120,548],[196,556],[267,548],[357,560],[437,546],[490,548],[558,536],[623,546],[722,530],[816,535]],r,4.4,7);
    mountain(g,fore,'#344955');
    for(let i=0;i<1800;i++){
      const x=r()*825-10,y=surface(fore,x)+r()*110,sz=1+r()**3*13;
      line(g,[[x,y],[x+sz*.38,y-sz*.08],[x+sz,y-sz*.02]],r()>.48?'#697d7e':'#263b48',.7+r());
    }
    for(let i=0;i<135;i++) {
      const x=r()*820-10,y=surface(fore,x)+r()*113,size=1.9+r()**3*8;
      line(g,[[x-size,y-size*.31],[x,y],[x+size*.2,y-size*.8]],'#263941',.6+r()*.7);
    }
  }
  function printTexture(g,r) {
    const image=g.getImageData(0,0,g.canvas.width,g.canvas.height), pixels=image.data;
    for(let i=0;i<pixels.length;i+=4) {
      const n=r(), grain=(n-.5)*11;
      const dry=n>.988 ? 8+r()*17 : 0;
      pixels[i]+=grain+dry;pixels[i+1]+=grain+dry*.89;pixels[i+2]+=grain+dry*.65;
    }
    g.putImageData(image,0,0);
  }
  function draw(canvas,index=0) {
    const number=Number(index), i=Number.isInteger(number)&&number>=0&&number<3?number:0;
    if (!cache[i]) {
      const plate=document.createElement('canvas');plate.width=1000;plate.height=800;
      const g=plate.getContext('2d',{willReadFrequently:true}),r=seed([3029,9348,57072][i]);
      g.scale(plate.width/W,plate.height/H);g.lineJoin='round';g.lineCap='round';
      [alpine,sea,night][i](g,r);
      scratches(g,r,4800,['rgba(229,215,177,.17)','rgba(55,64,43,.09)']);
      printTexture(g,r);cache[i]=plate;
    }
    const out=canvas.getContext('2d');
    out.save();out.setTransform(1,0,0,1,0,0);out.globalAlpha=1;out.globalCompositeOperation='source-over';
    out.imageSmoothingEnabled=true;out.imageSmoothingQuality='high';
    out.drawImage(cache[i],0,0,canvas.width,canvas.height);out.restore();
    return canvas;
  }
  globalThis.SlowPostcards={draw};
})();
