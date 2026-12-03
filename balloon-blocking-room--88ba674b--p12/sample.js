function sample() {
  const panels=[
    {id:'P1',name:'雾岸',x:12,y:12,w:936,h:263},
    {id:'P2',name:'灯室',x:12,y:287,w:461,h:351},
    {id:'P3',name:'回声',x:486,y:287,w:462,h:351}
  ];
  const dialogue=[
    ['还记得那个信号吗？','两短，一长。','今天海上没风。','那就再听一次。'],
    ['灯怎么停了？','发条松了。','我来扶住它。','慢一点。'],
    ['听见了吗？','从雾里来的。','两短，一长。','他们到家了。']
  ];
  const anchors={},zones=[],lines=[];
  for (let i=0;i<3;i++){
    const p=panels[i], names=['阿舟','小满'];
    const heads=[[[228,195],[739,187]],[[83,240],[367,231]],[[105,247],[370,259]]][i];
    heads.forEach(([cx,cy],j)=>{
      const key=p.id+'-'+names[j];
      anchors[key]={x:p.x+cx+(j?-1:1)*(i===0?26:38),y:p.y+cy+3};
      zones.push({id:'Z'+(i*2+j+1),panel:p.id,name:names[j]+'的脸',x:p.x+cx-(i?23:13),y:p.y+cy-(i?36:22),w:i?46:28,h:i?68:38});
    });
    const positions=i===0?[[122,47],[775,47],[296,117],[636,119]]:[[78,49],[388,49],[172,136],[297,136]];
    dialogue[i].forEach((text,j)=>{
      const [x,y]=positions[j],speaker=names[j%2];
      lines.push({id:'D'+String(i*4+j+1).padStart(2,'0'),panel:p.id,speaker,text,x:p.x+x,y:p.y+y,w:i?(j<2?134:118):210,h:i?65:61,size:i?17:18,dx:0,dy:0});
    });
  }
  return {version:1,title:'雾港来信',width:960,height:650,image:'assets/coast.png',panels,anchors,zones,lines,direction:'ltr',waivers:[]};
}
