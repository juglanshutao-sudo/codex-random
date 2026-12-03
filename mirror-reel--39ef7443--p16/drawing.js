/* Original vector artwork. Geometry is shared by the viewing atlas and printed sheets. */
(function(root){
  const TAU=2*Math.PI;
  const fmt=value=>Number(value.toFixed(3));
  const svg=(w,h,body)=>'<svg xmlns="http://www.w3.org/2000/svg" width="'+w+'" height="'+h+'" viewBox="0 0 '+w+' '+h+'">'+body+'</svg>';
  function actor(frame,n,kind){
    const a=TAU*frame/n, beat=Math.cos(a), lift=(1-beat)/2;
    if(kind==='marks') return '<g fill="#eeb45e" stroke="#382d35" stroke-width="1"><path d="M62 72h26V51l28 15-28 15v-7H62z"/><circle cx="65" cy="59" r="4"/></g><text x="90" y="94" text-anchor="middle" font-family="sans-serif" font-weight="bold" font-size="16" fill="#df874e">'+String(frame+1).padStart(2,'0')+'</text>';
    const pos=(x,y)=>x+' '+fmt(y);
    const leg=(hip,x,y,bend,color)=>'<path d="M'+pos(hip,1)+' Q'+pos(hip+bend,9)+' '+pos(x,y)+' l5 1" fill="none" stroke="'+color+'" stroke-width="3.5" stroke-linecap="round" stroke-linejoin="round"/>';
    const tail=fmt(-5+5*Math.sin(a-.7));
    return '<g transform="translate('+fmt(89+2*Math.sin(a))+' '+fmt(76-20*lift)+') rotate('+fmt(-6*Math.sin(a))+')">'+
      leg(-13,-18-10*Math.sin(a),12+beat*3,-8,'#873e2e')+leg(10,16+10*Math.sin(a),13+beat*3,6,'#873e2e')+
      '<g transform="rotate('+tail+' -16 0)"><path d="M-12 -3Q-23 -14 -35 -10Q-43 -8 -48 -17Q-47 -2 -36 2Q-24 7 -15 1Z" fill="#d56b38"/><path d="M-48 -17Q-46 -9 -39 -9L-35 -7l-6 5q-6 -5 -7 -15Z" fill="#f0d2a4"/></g>'+
      '<path d="M-20 -2Q-15 -12 -5 -11Q3 -11 12 -7L22 -14L24 -9Q20 3 10 6Q-1 8 -9 4L-17 6Z" fill="#d46b36"/>'+
      leg(-10,-13+12*Math.sin(a),14+beat*3,5,'#bc582f')+leg(11,14-12*Math.sin(a),13+beat*3,-2,'#c55d31')+
      '<path d="M12 -7L17 -19l4 5 4 -8 3 11 11 6 -12 5 -12 -1z" fill="#e38240"/><path d="M25 -18l1 6 -4 -1z" fill="#713d33"/><path d="M22 -3l13 -3 -7 5 -9 1z" fill="#f1d8aa"/><path d="M35 -7l4 2 -3 2z" fill="#37303a"/><circle cx="28" cy="-8.2" r="1.15" fill="#33303a"/>'+
      '<path d="M-12 -7q10 -4 17 1" fill="none" stroke="#f6a261" stroke-width="1.2"/></g>';
  }
  function backdrop(mode){
    if(mode==='plain')return '<rect width="800" height="380" fill="#efe2c3"/><path d="M140 309h520" stroke="#c6af88"/>';
    let stars='', grass='',orchard='';
    for(let i=0;i<68;i++){const x=(i*137+23)%801,y=(i*71+17)%247;stars+='<circle cx="'+x+'" cy="'+y+'" r="'+(i%5===0?'1.55':'.8')+'" fill="#d8cba5" opacity="'+(.36+(i%4)*.12)+'"/>';}
    for(let i=0;i<36;i++){const x=(i*257)%812,y=318+(i*47)%62;grass+='<path d="M'+x+' '+y+'q0 -8 -4 -12m4 12q3 -10 7 -13" fill="none" stroke="#778783" opacity=".45"/>';}
    function pine(x,y,h,color){return '<path d="M'+x+' '+(y-h)+'l'+(-h*.15)+' '+(h*.30)+'h'+(h*.08)+'l'+(-h*.19)+' '+(h*.31)+'h'+(h*.10)+'l'+(-h*.21)+' '+(h*.32)+'h'+(h*.32)+'v'+(h*.12)+'h'+(h*.09)+'v'+(-h*.12)+'h'+(h*.31)+'l'+(-h*.22)+' '+(-h*.32)+'h'+(h*.12)+'l'+(-h*.20)+' '+(-h*.31)+'h'+(h*.09)+'z" fill="'+color+'"/>';}
    for(let i=0;i<31;i++){const x=(i*83)%842-20;orchard+=pine(x,279+10*Math.sin(i),20+(i*43)%54,'#566875');}
    return '<rect width="800" height="380" fill="#243449"/>'+stars+'<circle cx="568" cy="106" r="59" fill="#e4b579"/><circle cx="555" cy="89" r="8" fill="#dfad6c"/><circle cx="595" cy="114" r="5" fill="#dba968"/><path d="M0 259Q87 202 177 232T330 228Q421 207 485 233Q600 177 663 210T800 196V380H0Z" fill="#485b6b"/>'+orchard+'<path d="M0 286Q126 253 265 283T527 270Q642 235 800 260V380H0Z" fill="#354e55"/><path d="M0 312Q143 275 294 302Q370 321 504 292Q668 264 800 296V380H0Z" fill="#263e43"/><path d="M0 341Q150 296 285 320T627 310Q750 294 800 305" fill="none" stroke="#657777" stroke-width="2"/>'+grass+pine(35,321,119,'#20373c')+pine(81,312,63,'#233a3f')+pine(755,321,118,'#20373c')+pine(791,322,82,'#20373c');
  }
  const plateText=(x,y,size,body,extra='')=>'<text x="'+x+'" y="'+y+'" font-size="'+size+'" '+extra+'>'+body+'</text>';
  const line=(x1,y1,x2,y2,extra='')=>'<line x1="'+x1+'" y1="'+y1+'" x2="'+x2+'" y2="'+y2+'" '+extra+'/>';
  function plate(body,title){
    return '<svg xmlns="http://www.w3.org/2000/svg" width="297mm" height="210mm" viewBox="0 0 297 210" lang="zh-CN"><title>'+title+'</title><style>@page { size: A4 landscape; margin: 0; }</style><rect width="297" height="210" fill="white"/><g font-family="Noto Sans CJK SC, Microsoft YaHei, sans-serif" fill="#26313c">'+body+'</g></svg>';
  }
  function ruler(x,y){
    return '<g transform="translate('+x+' '+y+')"><path id="scale-50mm" d="M0 -1.5v3m0 -1.5h50m0 -1.5v3" fill="none" stroke="#222" stroke-width=".35"/>'+plateText(0,5,2.8,'50 mm 校准尺 · A4 横向 · 100% · 无页边距')+
      plateText(0,9,2.6,'预览应为一页，试印后实量 50 mm 再制作。')+'</g>';
  }
  function stripOutline(width,height){
    const end=width+6;
    return '<path data-rule="cut" d="M0 0H'+width+'L'+end+' 1V'+(height-1)+'L'+width+' '+height+'H0Z" fill="none" stroke="#25333a" stroke-width=".37"/>';
  }
  function glueTab(width,height){
    let hatch='';
    for(let y=4;y<height-1;y+=3)hatch+=line(width+1,y,width+4,y-2,'stroke="#b59c7d" stroke-width=".25"');
    return hatch+line(width,0,width,height,'data-rule="join" stroke="#695e4d" stroke-width=".23" stroke-dasharray=".45 .85"')+plateText(width+3.2,height/2,2.7,'胶','text-anchor="middle" fill="#5b4734" stroke="white" stroke-width=".7" paint-order="stroke"');
  }
  function filmSheet(n,diameter,kind){
    const m=root.MirrorOptics.dimensions(n,diameter);
    let doc=plateText(10,9,5,'镜鼓放映所  /  画带与镜柱','font-weight="bold"')+
      plateText(10,15,3.1,n+' 面 · 外鼓内径 '+diameter+' mm · 有效周长 '+fmt(m.strip)+' mm · 每格 '+fmt(m.pitch)+' mm')+
      plateText(10,21,2.9,'粗实线裁外缘，保留粘舌。画带细点线为分格，只弯曲；镜柱虚线为折线。斜纹粘舌的印面涂胶。');
    for(let row=0;row<2;row++){
      const y=32+51*row, length=m.strip/2, first=row*n/2+1, last=first+n/2-1;
      doc+=plateText(10,y-2,3.15,'画带 '+(row+1)+' / 2　·　第 '+first+' 至 '+last+' 格　·　'+(row===0?'右端粘舌搭在第二段首格背面':'右端粘舌搭在第 1 格背面，合成圆环'));
      doc+='<g transform="translate(10 '+y+')"><rect width="'+length+'" height="'+m.height+'" fill="#f1e3c7"/>';
      for(let j=0;j<n/2;j++){
        const i=row*n/2+j, x=j*m.pitch;
        if(j)doc+=line(x,0,x,m.height,'data-rule="cell" stroke="#9a8d77" stroke-width=".18" stroke-dasharray=".25 .9"');
        doc+='<g transform="translate('+x+' 0)"><g transform="translate('+m.pitch+' 0) scale('+(-m.pitch/180)+' '+(m.height/120)+')">'+actor(i,n,kind)+'</g>'+plateText(1,m.height-1.2,2.45,String(i+1))+'<path d="M'+(m.pitch/2-1.1)+' .6h2.2l-1.1 1.7z" fill="#a74424"/></g>';
      }
      doc+=glueTab(length,m.height)+stripOutline(length,m.height)+'</g>';
    }
    const total=n*m.facet;
    doc+=plateText(10,136,3.15,'镜柱　·　单面 '+fmt(m.facet)+' × '+fmt(m.height)+' mm　·　内切半径 '+fmt(m.apothem)+' mm　·　沿虚线折，反光面朝外')+'<g transform="translate(10 139)">';
    for(let j=0;j<n;j++){
      const x=j*m.facet, number=j===0?1:n+1-j;
      if(j)doc+=line(x,0,x,m.height,'data-rule="fold" stroke="#5f655e" stroke-width=".27" stroke-dasharray="2 1"');
      doc+=plateText(x+m.facet/2,4.3,2.6,String(number),'text-anchor="middle"');
      doc+=line(x+m.facet/2,m.height-2,x+m.facet/2,m.height,'stroke="#ac4927" stroke-width=".35"');
    }
    doc+=glueTab(total,m.height)+stripOutline(total,m.height)+'</g>'+
      ruler(10,196)+plateText(92,194,3,'画带印面朝内，镜柱外面贴镜片。每面镜中心对准同号画格顶部的三角标。')+
      plateText(92,201,3,'镜柱粘舌搭在第 1 面背后。裁纸前先核对标尺实际长度。');
    return plate(doc,'镜鼓画带与镜柱，A4 实际尺寸');
  }
  function registrationJig(n,diameter){
    const m=root.MirrorOptics.dimensions(n,diameter);
    const radius=diameter/2, step=TAU/n, cx=98, cy=107;
    const coord=(angle,r)=>[cx+r*Math.sin(angle),cy+r*Math.cos(angle)];
    const xy=p=>p.map(fmt).join(',');
    const guide=(start,end,extra)=>line(...start,...end,extra);
    let doc=plateText(10,10,5,'装配定位底图  /  镜鼓放映所','font-weight="bold"')+
      plateText(10,17,3.1,'俯视 · 纸面朝上 · 外鼓内径 '+diameter+' mm · '+n+' 对同号中心'),
      polygon=[];
    doc+='<circle id="registration-ring" data-diameter-mm="'+diameter+'" cx="'+cx+'" cy="'+cy+'" r="'+radius+'" fill="none" stroke="#263f48" stroke-width=".42"/>';
    for(let i=0;i<n;i++){
      const a=-i*step, rCorner=m.apothem/Math.cos(step/2);
      polygon.push(xy(coord(a-step/2,rCorner)));
      const color=i===0?'#a74725':'#6b7c73';
      doc+=guide(coord(a,m.apothem),coord(a,radius),'data-guide="normal" stroke="'+color+'" stroke-width=".24" stroke-dasharray="1.4 1.1"');
      doc+=guide(coord(a,radius-2.8),coord(a,radius+1.7),'data-guide="band-centre" stroke="'+color+'" stroke-width=".45"');
      doc+=guide(coord(a,m.apothem-1.5),coord(a,m.apothem+1.5),'data-guide="mirror-centre" stroke="'+color+'" stroke-width=".48"');
      const [x,y]=coord(a,(radius+m.apothem)/2);
      doc+='<circle cx="'+x+'" cy="'+y+'" r="3" fill="white"/>'+plateText(x,y+1,3.2,String(i+1),'text-anchor="middle" fill="'+color+'" font-weight="bold"');
    }
    doc+='<polygon id="registration-core" points="'+polygon.join(' ')+'" fill="none" stroke="#263f48" stroke-width=".42"/>';
    doc+=line(cx-3,cy,cx+3,cy,'stroke="#a74725" stroke-width=".35"')+line(cx,cy-3,cx,cy+3,'stroke="#a74725" stroke-width=".35"')+
      '<circle cx="'+cx+'" cy="'+cy+'" r=".65" fill="none" stroke="#a74725" stroke-width=".25"/>'+plateText(cx,cy-6,3,'轴心','text-anchor="middle"');
    doc+=plateText(192,38,4.5,'对准两圈中心','font-weight="bold"')+
      plateText(192,49,3.1,'① 裁下两段画带、镜柱，按画带图上的顺序粘合。')+
      plateText(192,57,3.1,'② 将画带的内缘沿外圆摆正，棱柱贴合内多边形。')+
      plateText(192,65,3.1,'③ 让一号画格和一号镜面分别对准一号径线。')+
      plateText(192,73,3.1,'④ 顺着各径线逐对核查，再固定镜柱和画带。')+
      plateText(192,81,3.1,'⑤ 让支承轴穿过十字中心，转动时从上方看镜面。')+
      plateText(192,99,4,'核对尺寸','font-weight="bold"')+
      plateText(192,109,3.1,'外圈直径 '+diameter+' mm　·　轴心至镜面 '+fmt(m.apothem)+' mm')+
      plateText(192,117,3.1,'单镜面宽 '+fmt(m.facet)+' mm　·　每格弧长 '+fmt(m.pitch)+' mm')+
      plateText(192,125,3.1,'相邻径线夹角 '+fmt(360/n)+'°　·　轴心至画带 '+radius+' mm')+
      plateText(192,145,4,'校验观看方向','font-weight="bold"')+
      plateText(192,155,3.1,'换上方向校准片，印刷箭头朝左，镜中箭头朝右。')+
      plateText(192,163,3.1,'若镜面正对观察者时图案横偏，沿格中心标记校正。')+
      ruler(192,192)+plateText(10,201,2.9,'外圆和多边形均为定位轮廓，底图完整保留。图按纸张实际毫米生成；先用尺量测再安装。');
    return plate(doc,'镜鼓等比例装配定位底图');
  }
  root.MirrorArt={actor,backdrop,svg,filmSheet,registrationJig};
})(globalThis);
