(function(root) {
  "use strict";
  function blank() {
    return {format:'scratch-horizon/1',title:'空白刻片',angle:0,view:'combined',sequence:[-32,0,32],
      layers:[36,82,132].map(radius=>({radius,points:[]}))};
  }
  function lighthouse() {
    const scene=blank(); scene.title='灯塔夜航';scene.angle=-6;
    let seed=72219;
    const random=()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296;};
    const dot=(l,x,y,p=0.85)=>{if(x>=0&&x<=1000&&y>=0&&y<=590)scene.layers[l].points.push([+x.toFixed(2),+y.toFixed(2),+p.toFixed(2)]);};
    function line(l,x1,y1,x2,y2,step=4,power=.85,jitter=.2) {
      const steps=Math.max(1,Math.ceil(Math.hypot(x2-x1,y2-y1)/step));
      for(let j=0;j<steps;j++){
        const t=j/steps;
        dot(l,x1+(x2-x1)*t+(random()-.5)*jitter,y1+(y2-y1)*t+(random()-.5)*jitter,power*(.85+.25*random()));
      }
    }
    const poly=(l,coords,step,pow)=>coords.slice(1).forEach(([x,y],i)=>line(l,...coords[i],x,y,step,pow));
    function circle(l,cx,cy,rx,ry,start,end,step,power) {
      const n=Math.ceil(Math.max(rx,ry)*Math.abs(end-start)/step);
      for(let j=0;j<n;j++){let a=start+(end-start)*j/n;dot(l,cx+rx*Math.cos(a),cy+ry*Math.sin(a),power*(.85+.23*random()));}
    }
    // The night sky, stippled moon and mountain ridges lie on the far plate.
    for(let j=0;j<123;j++) {
      const x=40+920*random(),y=38+228*random(),mag=random();
      dot(0,x,y,.55+mag*.9);
      if(mag>.971){line(0,x-4,y,x+4,y,2,.69);line(0,x,y-5,x,y+5,2,.69);}
    }
    const mx=322,my=134,mr=58;
    circle(0,mx,my,mr,mr,0,Math.PI*2,2.6,1.18);
    for(let k=0;k<23;k++){
      const y=-52+k*4.6, extent=Math.sqrt(mr*mr-y*y);
      const end=extent*(.25+.75*(1-Math.abs(y)/60));
      for(let x=-extent+2;x<end;x+=3.8+2.3*random()){
        if(random()<.32+.54*(1-(x+extent)/(2*extent)))dot(0,mx+x,my+y+.8*Math.sin(x*.11),.64+.28*random());
      }
    }
    const ridges=[
      [[24,344],[108,319],[168,324],[225,294],[266,306],[332,269],[409,302],[453,290],[525,320],[596,307],[697,330],[783,317],[891,325],[971,319]],
      [[25,363],[116,356],[198,339],[269,346],[352,322],[431,332],[493,341],[551,331],[611,352],[686,340],[746,352],[862,335],[972,346]]
    ];
    ridges.forEach((ridge,ri)=>{
      poly(0,ridge,3.8,ri?.76:.96);
      for(let i=1;i<ridge.length;i++){
        const [a,b]=ridge[i-1],[c,d]=ridge[i];
        for(let x=a+5;x<c;x+=7+random()*5){
          const y=b+(d-b)*(x-a)/(c-a),len=8+random()*(ri?13:25);
          line(0,x,y+4,x-len*.75,y+len,5,ri?.34:.45);
        }
      }
    });
    // A ruled lantern, flared tower, diagonal daymark and roofed keeper's house.
    poly(1,[[620,349],[633,215],[655,215],[674,349]],2.6,1.18);
    poly(1,[[628,213],[660,213],[664,207],[624,207],[628,213]],2.4,1.22);
    poly(1,[[627,204],[627,183],[658,183],[658,204],[627,204]],2.2,1.28);
    poly(1,[[621,183],[643,168],[665,183],[621,183]],2.2,1.36);
    line(1,643,168,643,159,2,1.04);
    for(let x=631;x<=657;x+=6)line(1,x,185,x,202,2.8,.90);
    line(1,619,202,666,202,2.4,1.16);
    for(let x=620;x<=665;x+=6)line(1,x,202,x,209,2,.85);
    for(let y=219;y<=348;y+=3.5){
      const t=(y-215)/134,l=633-13*t,r=655+19*t;
      const mark=((y-218)/32)%2;
      for(let x=l+2;x<r;x+=3.3){
        const frac=(x-l)/(r-l),stripe=((y-218)/32+frac*.63)%2<1;
        if(random()<(stripe?.75:.16))dot(1,x,y+(random()-.5),stripe?.86:.58);
      }
    }
    poly(1,[[675,348],[675,325],[720,325],[720,348],[675,348]],3,1);
    poly(1,[[669,325],[686,309],[713,309],[726,325],[669,325]],2.8,1.12);
    for(let x=681;x<719;x+=5)line(1,x,329,x,347,3.7,.57);
    // Light rays are stippled on the same middle layer as the lantern.
    for(let k=0;k<7;k++){
      const endX=337+19*random(),endY=167+k*11;
      for(let t=.04;t<1;t+=.016+random()*.017){
        if(random()<.9-.60*t)dot(1,640+(endX-640)*t,194+(endY-194)*t,.39+.24*(1-t));
      }
    }
    circle(1,643,193,4,4,0,2*Math.PI,1.3,1.45);
    const hill=[[394,388],[452,381],[488,369],[538,370],[573,357],[616,349],[653,348],[698,351],[735,345],[765,349],[805,338],[847,339],[885,331],[930,330],[977,321]];
    poly(1,hill,3.1,1.02);
    for(let i=1;i<hill.length;i++){
      const [a,b]=hill[i-1],[c,d]=hill[i];
      for(let x=a+2;x<c;x+=4+random()*4){
        const y=b+(d-b)*(x-a)/(c-a),bottom=391+4*Math.sin(x*.04);
        line(1,x,y+4,x-(bottom-y)*.48,bottom,5,.47+.17*random());
      }
    }
    // Broken crests and a narrowing moon path make the near layer legible.
    for(let row=0;row<19;row++){
      const y=373+row*8.6,scale=.75+row/22;
      for(let x=17+random()*33;x<980;){
        const len=(6+random()*26)*scale, gap=(6+random()*33)*scale;
        if(y>397||x<400){
          for(let dx=0;dx<len;dx+=3.4+random()*2.1){
            dot(2,x+dx,y+(row%3)*.8+Math.sin((x+dx)*.034+row)*1.6,.32+.27*random());
          }
        }
        x+=len+gap;
      }
      let pathw=14+row*3.4,center=mx+Math.sin(row*1.2)*13;
      for(let j=0;j<3;j++){
        const x=center+(random()-.6)*pathw, length=(.4+.5*random())*pathw;
        line(2,x,y+j*1.1,x+length,y+j*1.1,3.3,.65+.38*random());
      }
    }
    return scene;
  }
  function moonpass(){
    const scene=blank();scene.title='一苇渡月';scene.sequence=[-34,0,34];
    function sample(layer,curve,steps,weight=1){
      for(let j=0;j<=steps;j++){
        const [x,y]=curve(j/steps);
        scene.layers[layer].points.push([+x.toFixed(2),+y.toFixed(2),weight]);
      }
    }
    function stroke(layer,pts,step,weight){
      for(let i=1;i<pts.length;i++){
        const [x,y]=pts[i-1],[u,v]=pts[i];
        sample(layer,t=>[x+(u-x)*t,y+(v-y)*t],Math.ceil(Math.hypot(u-x,v-y)/step),weight);
      }
    }
    function curve(layer,fn,steps,weight){sample(layer,fn,steps,weight);}
    // At zero phase the moon centre, mast and the centre of the near reflection share x = 500.
    const X=500,Y=175,R=87;
    curve(0,t=>[X+R*Math.cos(t*Math.PI*2),Y+R*Math.sin(t*Math.PI*2)],181,1.30);
    for(let k=-15;k<=15;k++){
      const dy=k*5.2,w=Math.sqrt(R*R-dy*dy);
      const right=w*(.11+.22*Math.cos(k*.19));
      stroke(0,[[X-w+1,Y+dy],[X+right,Y+dy]],4.5,.75);
    }
    for(let row=0;row<3;row++){
      curve(0,t=>[49+t*898,343+row*12-25*Math.sin(2.9*t+.6)**2-24*Math.sin(7.5*t+row*.25)**4],198,.66-row*.08);
    }
    for(let k=0;k<66;k++){
      const x=52+(k*157%895),y=43+(k*67%196);
      if(Math.hypot(x-X,y-Y)>R+6)scene.layers[0].points.push([x,y,.62+(k%5)*.12]);
    }
    // The lateen sail's stitched ribs grow shorter toward the bow.
    stroke(1,[[500,153],[500,372]],2.8,1.36);
    stroke(1,[[503,170],[617,347],[506,333],[503,170]],2.4,1.35);
    for(let k=1;k<=19;k++){
      const t=k/20;
      const left=[503+3*t,170+163*t],right=[503+114*t,170+177*t];
      const bend=8*t;
      curve(1,s=>[left[0]+(right[0]-left[0])*s,left[1]+(right[1]-left[1])*s+bend*Math.sin(s*Math.PI)],
        Math.max(2,Math.round(t*27)),.77+(k%3)*.11);
    }
    stroke(1,[[495,202],[424,337],[493,326],[495,202]],3,1.02);
    for(let k=1;k<13;k++){
      const t=k/13;
      stroke(1,[[495-2*t,202+124*t],[495-71*t,202+135*t]],4,.70);
    }
    stroke(1,[[404,356],[475,370],[608,363],[648,348],[623,379],[568,392],[455,391],[421,380],[404,356]],2.7,1.38);
    for(let k=1;k<=5;k++)
      curve(1,t=>[421+208*t,359+6*k+8*Math.sin(t*Math.PI)-9*t],56,.68+k*.055);
    // Broken waterlines leave a breathing space around the central moon path.
    for(let row=0;row<22;row++){
      const y=400+row*6.3,w=16+row*2.15;
      for(let j=-2;j<=2;j++){
        const a=X+j*w*.38+Math.sin(row*1.4+j)*3;
        stroke(2,[[a,y],[a+w*.32,y+.8*Math.sin(row)]],3,.85+(2-Math.abs(j))*.12);
      }
      for(let j=0;j<8;j++){
        const a=48+((j*127+row*43)%880),len=12+(j*17+row*13)%35;
        if(Math.abs(a-X)<w+32)continue;
        curve(2,t=>[a+t*len,y+1.7*Math.sin(t*3+j)],Math.ceil(len/4),.51+(j%3)*.1);
      }
    }
    return scene;
  }
  const api={blank,lighthouse,moonpass};
  if(typeof module==='object'&&module.exports)module.exports=api;else root.Scenes=api;
})(globalThis);
