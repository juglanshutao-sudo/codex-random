/* Original drawing. All marks are drawn at source resolution in a repeatable order. */
function drawTideline() {
  const w=820,h=500, c=document.createElement("canvas");
  c.width=w; c.height=h;
  const g=c.getContext("2d",{willReadFrequently:true});
  const palette=Ink.palette("#fff5df",["#f76b42","#58b7ae","#314e69"].map(color=>({color})));
  const color=i=>"rgb("+palette[i].rgb.join(",")+")";
  let seed=4822;
  function rand(){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296;}
  function fill(d,i) {g.fillStyle=color(i); g.fill(new Path2D(d));}
  function line(d,i,width=1.8){g.lineWidth=width;g.strokeStyle=color(i);g.lineCap="round";g.stroke(new Path2D(d));}
  function ellipse(x,y,rx,ry,i,angle=0){g.fillStyle=color(i);g.beginPath();g.ellipse(x,y,rx,ry,angle,0,2*Math.PI);g.fill();}
  g.fillStyle=color(0);g.fillRect(0,0,w,h);
  // Sun disc with hand-cut, slightly irregular ray groups.
  ellipse(285,155,123,123,1);
  for(let i=0;i<120;i++){
    const a=rand()*Math.PI*2, r=140+rand()*32, len=4+rand()*16;
    const x=285+Math.cos(a)*r, y=155+Math.sin(a)*r;
    if(y>19 && y<230)line('M'+x+' '+y+'l'+(Math.cos(a)*len)+' '+(Math.sin(a)*len),1,.7+rand()*.9);
  }
  // Background islands and the intervening bands of the estuary.
  fill("M0 203 Q30 195 55 199 Q88 204 126 194 Q169 176 210 183 L247 174 Q300 167 343 198 L374 211 L0 235Z",2);
  fill("M0 215 Q43 202 75 208 Q109 218 149 209 L193 205 Q231 199 267 208 L302 218 L0 239Z",6);
  fill("M502 229 Q555 207 599 216 Q635 197 680 192 Q711 190 743 172 Q781 162 820 173 L820 248 L455 246Z",2);
  fill("M565 235 L621 225 Q654 230 697 215 Q763 200 820 208 L820 248 L556 247Z",4);
  fill("M0 231 Q99 224 204 230 T420 230 Q617 227 820 238 L820 500 L0 500Z",2);
  // Retreating waves use sharp slivers which taper like gouges.
  for(let r=0;r<20;r++){
    const y=239+r*12.5;
    for(let k=0;k<12;k++){
      const x=rand()*835-27, len=10+rand()*(r*2+47), rise=1+rand()*2.8;
      fill('M'+x+' '+y+'q'+(len*.35)+' '+(-rise)+' '+len+' '+(rand()*2-.8)+'q'+(-len*.5)+' '+(rise+rand()*2)+' '+(-len)+' 0z',rand()<.78?0:6);
    }
  }
  // Legs and ankle joints stand behind the wing.
  fill("M495 323 C493 343 488 366 486 380 L473 433 L459 439 L442 440 L440 442 L461 443 L480 438 L497 440 L505 438 L482 435 L493 383 Q502 371 500 365 L509 325Z",4);
  fill("M538 324 L553 365 Q562 374 552 381 L534 419 L533 425 L553 431 L564 432 L560 435 L536 432 L523 428 L508 430 L507 427 L526 422 L545 377 L543 372 L525 332Z",6);
  line("M496 342 L490 373 M548 385 L536 411",0,1.8);
  // The trailing crest, long beak, neck, shoulder and body.
  fill("M371 116 Q395 109 427 114 Q452 116 470 112 Q454 122 413 122 L458 131 Q420 131 392 125Z",4);
  fill("M360 121 L274 145 L267 148 L301 147 L365 138 L378 124Z",1);
  fill("M269 148 L366 132 L356 140 L302 148Z",5);
  fill("M348 126 C358 110 379 104 398 115 C425 131 428 150 421 171 C417 187 407 202 415 213 C420 221 448 222 474 232 C505 239 526 260 544 287 L593 332 L574 345 L518 339 Q484 338 463 315 C440 286 436 267 407 254 C381 244 368 225 372 207 C375 187 398 161 389 145 C383 137 367 138 356 138Z",4);
  fill("M352 126 Q367 114 386 119 Q404 127 405 143 C408 164 383 191 383 211 C383 227 402 242 418 250 Q432 259 443 277 C433 258 427 242 416 235 C397 223 392 215 396 202 C401 184 417 164 416 145 C414 129 402 117 389 113 Q366 109 352 126Z",0);
  fill("M348 127 Q363 118 381 123 Q389 128 395 133 Q379 129 364 132 L355 138Z",2);
  ellipse(370,125,5,4,0);ellipse(370,125,2.6,2.7,5);
  line("M348 132 Q360 129 370 132",4,1.4);
  // Wing silhouette and three levels of cut feather vanes.
  fill("M426 228 C451 208 485 213 519 225 C566 242 588 274 626 308 L686 356 L642 345 L670 364 L625 351 L643 366 L590 352 L599 360 Q545 348 508 333 C477 319 453 298 436 271 Q423 250 426 228Z",4);
  fill("M435 227 Q468 209 507 227 Q559 249 592 283 C570 274 549 260 521 254 Q479 240 452 246Z",2);
  fill("M445 235 Q479 221 516 238 Q545 251 558 262 Q522 245 494 244 Q471 242 449 252Z",6);
  for(let j=0;j<14;j++){
    const x=438+j*6.2,y=243+j*.55,len=51+j*6.2,dy=35+j*2.9;
    fill('M'+x+' '+y+'q'+(len*.30)+' '+(dy*.7)+' '+len+' '+dy+'q'+(-len*.52)+' '+(-dy*.21)+' '+(-len)+' '+(-dy)+'z',j%4===1?2:0);
  }
  for(let j=0;j<10;j++){
    const x=468+j*8.6,y=272+j*2.3,dx=48+j*4,dy=40+j*.5;
    fill('M'+x+' '+y+'q'+(dx*.22)+' '+(dy*.48)+' '+dx+' '+dy+'q'+(-dx*.52)+' '+(-dy*.24)+' '+(-dx)+' '+(-dy)+'z',j%3===0?6:2);
  }
  for(let j=0;j<9;j++){
    const x=381+j*.67,y=204+j*2,dx=13+j*2.35,dy=25+j*.8;
    line('M'+x+' '+y+'q1 15 '+dx+' '+dy,2,1.2);
  }
  // Foreground banks and reed blades frame the bird without obscuring it.
  fill("M0 422 Q42 415 78 437 Q117 446 167 461 L241 470 L269 479 Q172 478 125 491 L107 500 L0 500Z",4);
  fill("M820 386 Q791 389 756 407 Q728 424 707 441 L649 458 Q709 455 682 473 L641 500 L820 500Z",6);
  function reeds(baseX,baseY,n,side){
    for(let i=0;i<n;i++){
      const x=baseX+rand()*64, y=baseY+rand()*11, dx=(rand()-.48)*92+side*8, tall=35+rand()*94;
      const endx=x+dx,endy=y-tall,thick=2+rand()*4;
      fill('M'+x+' '+y+'Q'+(x+dx*.15)+' '+(y-tall*.6)+' '+endx+' '+endy+'Q'+(x+dx*.2+thick)+' '+(y-tall*.5)+' '+(x+thick*1.25)+' '+y+'Z',i%5===0?6:4);
      if(i%6===0){line('M'+x+' '+y+'Q'+(x+dx*.2)+' '+(y-tall*.5)+' '+endx+' '+endy,4,1.6);ellipse(endx,endy-5,2.7,11,5,dx*.011);}
    }
  }
  reeds(-12,435,24,-1);reeds(743,419,27,1);reeds(84,466,12,-1);
  for(let k=0;k<150;k++){
    const x=rand()*820,y=rand()*78+420;
    if(x<140-(475-y)*1.3||x>730+(450-y)*.75)line('M'+x+' '+y+'l'+(4+rand()*12)+' '+(-rand()*2),rand()<.65?0:2,1.1);
  }
  // Dry ink and paper pinholes, finer than the structural carving marks.
  for(let i=0;i<3200;i++){
    const x=rand()*w,y=rand()*h;
    g.fillStyle=i%13===0?color(6):color(0);
    g.fillRect(x,y,.5+rand()*1.7,.5+rand());
  }
  return c;
}
