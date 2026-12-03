'use strict';
const Scenes=(()=>{
  // All geometry is drawn into stable integer indices, including every highlight.
  const coast=['#202b38','#393f52','#555368','#7a687c','#a77e88','#c99691','#e9ac91','#ffc89d',
    '#ffe3ac','#fff2cd','#52424c','#353f42','#69736a','#93a397','#424b50','#bea897',
    '#40666c','#54818a','#77a1a0','#a1b8a7','#f9ae87','#ffcd99','#ffe1ad','#e0967e',
    '#c86c4e','#e98b66','#fad58b','#fff1b0'];
  const neon=['#141825','#25283b','#333753','#45435d','#595069','#6e617c','#877991','#a3a6a8',
    '#c6c6aa','#eee4bb','#4e354e','#394244','#566759','#8c9670','#363844','#a58473',
    '#253c54','#34556a','#548087','#8da8a1','#8c4254','#c75467','#ee867a','#ffab88',
    '#7d8658','#a2b269','#cfd477','#f8eca0'];
  function base(title,palette,w=160,h=88){return {format:'cycle-plates/1',title,width:w,height:h,frameMs:100,palette:[...palette],pixels:Array(w*h).fill(0),bands:[]};}
  function tools(p){
    const dot=(x,y,c)=>{x=Math.floor(x);y=Math.floor(y);if(x>=0&&x<p.width&&y>=0&&y<p.height)p.pixels[y*p.width+x]=c;};
    const rect=(x,y,w,h,c)=>{for(let j=y;j<y+h;j++)for(let i=x;i<x+w;i++)dot(i,j,c);};
    const poly=(points,c)=>{
      for(let y=0;y<p.height;y++){
        const xs=[];
        for(let i=0;i<points.length;i++){const [ax,ay]=points[i],[bx,by]=points[(i+1)%points.length];
          if((ay<=y&&by>y)||(by<=y&&ay>y))xs.push(ax+(y-ay)*(bx-ax)/(by-ay));}
        xs.sort((a,b)=>a-b);
        for(let i=1;i<xs.length;i+=2) rect(Math.ceil(xs[i-1]),y,Math.ceil(xs[i])-Math.ceil(xs[i-1]),1,c);
      }
    };
    let seed=939111;
    const random=n=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return Math.floor(seed/4294967296*n);};
    return {dot,rect,poly,random};
  }
  function bands(a,b,c){return [a,b,c].map((name,i)=>({name,start:16+i*4,end:19+i*4,step:1,hold:[2,3,4][i],dir:i===1?-1:1,phase:0}));}
  function harbor(){
    const p=base('落照岬灯',coast),{dot,rect,poly,random}=tools(p);
    [3,4,5,6,7].forEach((c,i)=>rect(0,[0,8,20,32,44][i],160,[8,12,12,12,11][i],c));
    // Cloud shelves against a low sun.
    for(let i=0;i<45;i++){let y=random(48),x=random(164)-5;
      rect(x,y,3+random(21),1,[3,4,5,6,7][y<8?0:y<20?1:y<32?2:y<44?3:4]+(i%3===0?-1:1));}
    for(let y=8;y<45;y++)for(let x=38;x<80;x++)if((x-60)**2+(y-26)**2<=15.8**2)dot(x,y,y>34?8:9);
    rect(42,34,37,1,7);rect(42,37,37,1,7);rect(51,40,23,1,7);
    poly([[0,43],[12,38],[20,39],[38,32],[49,36],[65,45],[86,40],[108,30],[124,35],[139,29],[160,35],[160,55],[0,55]],4);
    poly([[0,51],[21,46],[35,47],[52,42],[67,45],[79,42],[91,44],[112,37],[135,44],[160,37],[160,55],[0,55]],3);
    rect(0,51,160,37,16);
    for(let y=51;y<88;y++){for(let i=0;i<14;i++){
      const x=random(160),c=16+random(4);rect(x,y,1+random(1+Math.floor((y-47)/3)),1,c);
    }const x=60+random(15)-7;rect(x-random(8)-(y-50)/6,y,4+random(12)+(y-50)/3,1,20+((y+random(3))%4));}
    // Headland, stratified rock, lighthouse, keeper's house, cypress.
    poly([[82,57],[89,51],[100,48],[107,44],[119,43],[130,45],[138,40],[151,42],[160,37],[161,89],[122,89],[118,78],[112,73],[102,70],[99,66],[91,65]],10);
    poly([[83,57],[96,50],[106,49],[111,46],[124,45],[134,48],[147,43],[160,43],[160,50],[147,51],[141,54],[123,53],[115,56],[101,55],[93,59]],12);
    poly([[90,58],[107,54],[120,55],[111,57],[101,59],[105,61],[99,62]],15);
    poly([[107,65],[119,62],[131,63],[127,65],[114,65],[112,69]],2);
    poly([[121,78],[136,74],[153,75],[146,77],[128,78]],2);
    poly([[102,49],[106,22],[111,22],[116,49]],8);
    poly([[109,22],[111,22],[116,49],[110,49]],15);
    poly([[104,32],[113,32],[114,37],[104,37]],24);
    rect(103,21,11,2,0);rect(105,16,7,5,10);rect(106,17,2,3,26);rect(109,17,2,3,27);
    poly([[102,16],[108,11],[114,16],[114,17],[102,17]],10);rect(108,9,1,4,0);
    rect(108,41,2,4,10);rect(106,27,2,2,1);rect(117,40,10,6,15);
    poly([[115,40],[121,35],[129,40],[129,41],[115,41]],24);rect(122,42,2,3,10);
    function tree(x,y,h){rect(x,y-h,1,h,0);
      for(let j=0;j<h-2;j++){let w=Math.max(1,Math.floor((j+2)/4)-(j%5===4?1:0));rect(x-w,y-h+j,2*w+1,1,j%6===3?11:0);}}
    [[136,47,14],[144,46,19],[151,46,14],[157,45,21],[129,48,10],[4,74,12]].forEach(a=>tree(...a));
    poly([[0,71],[7,69],[16,74],[25,76],[30,82],[46,86],[51,89],[0,89]],11);
    for(let i=0;i<58;i++){let x=random(160),y=46+random(42);if([10,11,12].includes(p.pixels[y*160+x]))rect(x,y,1+random(3),1,14);}
    for(const [x,y] of [[24,23],[29,19],[82,29]]){dot(x,y,2);dot(x+1,y+1,2);dot(x+2,y,2);}
    p.bands=bands('海面波纹','落日倒影','灯室暖光');return p;
  }
  function arcade(){
    const p=base('夜雨商店',neon),{rect,poly,random}=tools(p);
    rect(0,0,160,88,1);
    for(let x=-3;x<160;){let w=9+random(13),y=2+random(19);rect(x,y,w,55-y,2);
      for(let j=y+3;j<40;j+=5)for(let k=x+2;k<x+w-2;k+=4)if(random(3))rect(k,j,2,2,random(3)+3);x+=w+2;}
    rect(0,51,160,37,16);
    for(let j=52;j<88;j++)for(let k=0;k<15;k++)rect(random(160),j,2+random((j-43)/2),1,16+random(4));
    function shop(x,y,w,sign){rect(x,y,w,54-y,0);rect(x+2,y+2,w-4,52-y,3);
      rect(x+2,y+2,w-4,8,sign);rect(x+4,y+3,w-8,5,1);
      for(let k=x+5;k<x+w-7;k+=5){rect(k,y+4,3,1,sign+2);rect(k+1,y+5,1,2,sign+1);}
      rect(x+1,y+11,w-2,2,sign+1);for(let k=x+2;k<x+w-5;k+=7){
        rect(k,y+15,6,48-y-15,6);rect(k+1,y+16,3,45-y-16,sign+2);
        rect(k,y+21,6,1,1);}rect(x+2,49,w-4,2,5);}
    shop(7,25,30,20);shop(42,19,49,24);shop(96,23,32,20);
    rect(56,12,25,7,4);rect(58,13,21,4,1);rect(61,14,14,1,26);
    rect(115,6,12,19,1);rect(116,7,10,17,21);rect(118,9,6,13,10);
    for(let i=10;i<22;i+=4){rect(119,i,4,1,23);rect(120,i,1,3,22);}
    for(let i=0;i<120;i++){let x=random(138),y=55+random(32);if((x>10&&x<33)||(x>50&&x<84)||(x>104&&x<126))rect(x,y,1+random(9),1,(x<40||x>90?20:24)+random(4));}
    rect(137,13,2,55,0);rect(132,13,10,2,0);rect(132,15,5,2,8);
    poly([[0,63],[16,63],[22,70],[28,70],[32,75],[32,80],[0,80]],0);
    poly([[3,65],[14,65],[18,70],[3,70]],3);rect(25,73,4,2,23);rect(0,77,29,1,3);
    p.bands=bands('街面积水','朱红霓虹','招牌电光');return p;
  }
  return {harbor,arcade,blank:(title,w,h)=>base(title,coast,w,h)};
})();
