"use strict";
// Each piece is positive paper. Lines are cuts left in the frame.
const Scenery = (() => {
  const shape = d => ({path:new Path2D(d)});
  const line = (d, weight) => ({path:new Path2D(d), weight});
  const rect = (x,y,w,h) => shape(`M${x} ${y}h${w}v${h}h-${w}Z`);
  const disk = (x,y,r) => {
    const path = new Path2D(); path.arc(x,y,r,0,Math.PI*2); return {path};
  };
  const star = (x,y,r) => shape(`M${x} ${y-r} q1 ${r-1} ${r} ${r} q-${r-1} 1 -${r} ${r} q-1 -${r-1} -${r} -${r} q${r-1} -1 ${r} -${r}Z`);
  const wire = (x) => line(`M${x} 0 q-3 17 0 38`,2);
  const beam = (x,y,w) => [rect(x,y,w,5), rect(x,y+9,w,2)];
  function awning(x,y,w){
    const a=[rect(x,y,w,8)];
    for(let i=x;i<x+w-2;i+=21) a.push(shape(`M${i} ${y+7}h21v6q-10 13 -21 0Z`));
    return a;
  }
  const distant = [
    ...[[34,84,5],[108,42,3],[805,63,5],[837,132,3],[64,164,3]].map(a=>star(...a)),
    line("M0 351l26-3 12-8 15 7 34-3 11 4 42-3 28 6m542-5 34-4 12 1 29-4 7 3 41-3 57 4",2),
    ...beam(-5,369,890), rect(0,407,880,28),
    ...Array.from({length:28},(_,i)=>rect(i*35,398+(i%3)*2,19,1.4))
  ];
  // A peaked timber kiosk, with open air inside its roof and its windows.
  const kiosk = [
    shape("M90 129L249 47Q255 43 261 45L407 110 408 121 256 62 94 143Z"),
    line("M119 120L255 58 386 112",3),
    shape("M119 134L254 70 375 121 375 133Z"),
    ...awning(101,137,291), rect(111,157,11,202), rect(126,160,4,198),
    rect(364,157,10,198),rect(108,350,275,9),
    rect(119,285,242,8), ...beam(119,298,242),
    ...Array.from({length:17},(_,i)=>rect(125+i*14,312,2.2,36)),
    rect(137,167,6,103),rect(140,167,59,5),rect(197,169,4,97),
    rect(139,213,60,3),rect(168,169,3,98),
    line("M142 265L197 180",2), rect(107,274,271,8),
    // The brass finial and the ticket seller's projecting counter.
    disk(254,40,5),rect(252,33,4,12),shape("M338 273h72l-8 7h-64Z"),
  ];
  const seller = [
    shape("M225 275L227 245Q226 223 239 212L249 208L251 199Q240 190 243 174Q245 159 260 157Q277 154 281 171L279 179L285 184L280 186L279 193Q277 198 268 199L268 207Q277 209 284 217L295 229L315 217L321 223L296 244Q289 246 282 240L276 235L281 275Z"),
    shape("M238 171Q238 156 253 152Q272 148 279 159L291 165Q274 169 253 170Z"),
    line("M316 219q4-3 7-9m-6 9 11-3",3.5)
  ];
  const frontDoor = [
    shape("M435 95L546 73 546 346 435 365Z M445 108L445 348 534 333 534 90Z"),
    shape("M449 222L530 207 530 325 449 340Z M459 234L459 324 519 314 519 222Z"),
    rect(483,101,4,105),line("M446 167L535 149",4),disk(452,229,5),
    // Full-figure usher leans back from the swung door.
    shape("M619 166Q613 160 614 148Q615 131 629 126Q645 123 652 137L654 149L650 159L643 164L645 172Q656 175 663 187L673 221L666 252L650 261L651 280L664 332L680 342L681 350L654 350L640 324L628 291L615 317L594 349L572 349Q569 345 577 340L584 336L601 302L605 282L596 270L600 246L598 218L585 229L560 226L536 231L531 225L545 217L557 217L580 216L599 191Q607 180 618 175Z"),
    shape("M611 147Q602 147 604 143L615 138Q619 120 634 120Q651 119 655 136L661 139Q660 143 650 144Z"),
    line("M532 224l-9-2m13 2-6-7",3),
    shape("M648 176l14 8 17 36 -4 23 -10-1 3-22Z"),
    shape("M607 278L594 339 577 339 599 268Z")
  ];
  // The door and the usher's hand share one moving cut. The jamb stays on the rear sheet.
  const openingBack = [...kiosk,
    rect(375,88,220,12),rect(379,102,16,248),rect(581,100,14,250),
    rect(394,103,187,4),rect(393,343,188,7),
    line("M379 89l-11-11h227l13 10",5),line("M381 352h216l16 10H367Z",4),
    line("M382 121h17m-17 100h17m-17 99h17",4),
    // Ticket roll, its counterweight and a bell take the greeter's place.
    line("M283 151v31",2),shape("M279 181q-10 7-10 20l-5 6h37l-5-6q-1-13-11-20Z"),disk(283,209,3),
    rect(224,265,55,7),rect(231,259,45,4),disk(240,249,9),line("M241 249l24 7",3)
  ];
  function transformed(pieces,dx,dy){
    const matrix=new DOMMatrix().translate(dx,dy);
    return pieces.map(piece=>{
      const path=new Path2D();
      path.addPath(piece.path,matrix);
      return {...piece,path};
    });
  }
  function doorScene(degrees){
    const rad=degrees*Math.PI/180;
    const left=395, reach=181*Math.cos(rad), rise=35*Math.sin(rad);
    function point(u,v){
      return [left+reach*u,108+240*v+rise*u*(2*v-1)];
    }
    const p=(u,v)=>point(u,v).join(" ");
    const quad=(a,b,c,d)=>"M"+p(a,b)+"L"+p(c,b)+"L"+p(c,d)+"L"+p(a,d)+"Z";
    const leaf=[
      shape(quad(0,0,1,1)+" "+quad(.07,.06,.93,.50)+" "+quad(.08,.61,.92,.94)),
      line("M"+p(.50,.055)+"L"+p(.50,.5),4),
      line("M"+p(.065,.29)+"L"+p(.935,.29),4),
      line("M"+p(.17,.69)+"L"+p(.82,.69)+"L"+p(.82,.87)+"L"+p(.17,.87)+"Z",3),
      ...[.12,.80].map(v=>rect(left-4,108+v*240,12,10))
    ];
    const [kx,ky]=point(.90,.55);
    leaf.push(disk(kx,ky,8),line(`M${kx} ${ky}q10 7 20 0`,6));
    const hx=kx+15, hy=ky+1;
    const torsoX=685-(576-(left+reach))*.65;
    const torsoY=3*Math.sin(rad);
    const body=[
      // Cap brim and nose face the door. A triangular gap remains between the legs.
      shape("M-16 168Q-22 165-27 154L-34 152-26 145Q-28 130-18 122Q-6 114 7 121Q21 131 14 147L6 161 9 173Q26 180 34 204L48 251 30 264 44 291 89 339 99 341 105 351 81 351 31 314 9 289 -9 316 -33 353 -61 354Q-67 351-60 345L-48 339 -25 295 -18 266 -30 256 -34 223 -40 206 -35 184 -20 176Z"),
      shape("M-39 139L-34 134 -28 132Q-26 112-12 109Q5 104 15 117L22 131 16 136Q-9 132-39 143Z"),
      line("M12 177l24 21 21 35 -7 25 -12-2 3-20 -21-31",8),
      line("M-31 251l-5 25 10 6",6)
    ];
    // Shoulder, elbow, palm, thumb and fingers flex as the free edge moves.
    const shoulderX=torsoX-22, shoulderY=190+torsoY;
    const elbowX=hx+(shoulderX-hx)*.48, elbowY=hy+14-degrees*.12;
    const arm=shape(`M${shoulderX+4} ${shoulderY-8} Q${shoulderX-12} ${shoulderY-12} ${shoulderX-21} ${shoulderY+2} L${elbowX} ${elbowY-7} L${hx+18} ${hy-3} Q${hx+12} ${hy-8} ${hx+8} ${hy-12} Q${hx+2} ${hy-17} ${hx} ${hy-12} L${hx+5} ${hy-4} L${hx-7} ${hy-6} Q${hx-14} ${hy-6} ${hx-12} ${hy-1} L${hx-5} ${hy+4} Q${hx-3} ${hy+12} ${hx+11} ${hy+10} L${elbowX+6} ${elbowY+10} Q${elbowX+12} ${elbowY+11} ${elbowX+21} ${elbowY+4} L${shoulderX+13} ${shoulderY+12}Z`);
    return [{z:96,pieces:distant},{z:81,pieces:openingBack},
      {z:64,pieces:[...leaf,...transformed(body,torsoX,torsoY),arm]}];
  }
  // Close-up of an exchange. Individual paper fingers leave a gap around the ticket.
  const exchangeFrame=[
    ...awning(-10,16,900),rect(0,0,880,14),rect(48,38,8,295),rect(59,38,2,288),
    rect(820,38,10,295),rect(816,40,2,290),...beam(0,332,880),rect(0,344,880,8),
    ...Array.from({length:24},(_,i)=>rect(i*38,357,3,39)),
    line("M80 66q263-42 444 0",2),star(725,79,4),star(743,96,2.5),
    // Hanging numbered ticket roll, drawn as a spiral strip.
    wire(113),line("M113 38v24",2),disk(113,71,9)
  ];
  const give=[
    shape("M-35 174L119 161 160 143 235 157 283 177Q313 180 351 166L387 151Q402 143 410 149Q417 155 405 163L373 183L418 180Q430 180 431 185Q432 192 419 196L376 208L403 207Q415 207 415 214Q414 219 403 222L367 230Q338 237 312 230L280 222 246 226 173 257 120 253 -35 279Z"),
    shape("M-12 172L123 154 149 146 172 245 139 263 -15 282Z"),
    line("M173 142L196 246",5),
    // Ticket with notches, punched holes and a perforated stub.
    shape("M405 157L506 139 509 154Q501 158 510 163L514 184 416 203 412 187Q421 182 410 177Z M422 167a3 3 0 1 0 6 0a3 3 0 1 0 -6 0 M476 155l1 6 3-1 -1-6Z M478 165l1 6 3-1 -1-6Z M480 175l1 6 3-1 -1-6Z M433 168l1 4 29-6 -1-4Z M435 178l1 3 20-4 -1-3Z")
  ];
  const take=[
    shape("M911 190L762 213L714 208 670 195 622 187Q597 183 572 186L552 184 524 172Q514 167 510 173Q507 178 517 185L538 200L516 201 494 196Q482 194 481 201Q480 206 492 212L525 222 555 223 524 228 512 226Q502 225 502 230Q501 236 513 239L541 245 568 243Q566 248 554 249L535 251Q525 253 530 259Q539 265 556 263L594 257 619 246Q635 240 652 245L689 254 721 286 909 297Z"),
    shape("M722 205L749 209 767 216 752 288 720 290 699 266Z"),
    line("M739 217L723 275",3),
  ];
  const lampFrame=[
    ...distant,...beam(35,84,256),rect(53,93,8,261),rect(271,93,11,260),
    ...Array.from({length:9},(_,i)=>rect(61,96+i*15,210,10)),
    ...beam(49,250,232),rect(62,267,206,75),
    line("M402 -8q36 57 155 67t194-43",3),
    ...[[747,77,3],[721,113,4],[794,165,5],[803,220,3],[340,125,4]].map(a=>star(...a))
  ];
  const shade=[
    line("M520 -5Q523 39 521 85",5),rect(513,77,18,19),
    shape("M511 91Q504 106 496 111Q465 129 446 158L594 158Q580 137 557 122L535 105 531 92Z"),
    line("M440 160Q520 172 600 160",5),
    shape("M500 165Q500 181 510 187L514 192L527 192L530 187Q541 180 541 165Z"),
    line("M562 159v73",2), ...Array.from({length:11},(_,i)=>disk(562,164+i*6,2.3)),
    shape("M562 229Q551 237 557 248Q562 254 567 248Q574 239 562 229Z")
  ];
  const pull=[
    shape("M771 440L688 347 649 308 624 295Q603 291 594 279L583 263 567 250Q560 246 563 241Q566 237 576 242L596 254L579 232 570 222Q564 215 569 212Q575 208 581 215L597 231L586 210Q580 202 585 198Q591 195 597 204L613 229L604 207Q601 199 607 198Q613 197 618 207L635 232Q645 241 654 252L662 268L700 299 811 387 854 440Z"),
    shape("M655 308l31-40 19 14 -32 45Z"),
    line("M681 329l33-41",5),disk(694,324,4)
  ];
  return [
    {atPose:doorScene,title:"开门",time:"18:40",caption:"钥匙转了半圈，门把暮色让进亭里。",paper:["售票亭","开门人"],layers:[{z:96,pieces:distant},{z:81,pieces:[...kiosk,...seller]},{z:64,pieces:frontDoor}]},
    {title:"递票",time:"23:17",caption:"最后一张票，在两只手之间停了一拍。",paper:["递票的手","接票的手"],layers:[{z:96,pieces:exchangeFrame},{z:81,pieces:give},{z:64,pieces:take}]},
    {title:"收灯",time:"01:05",caption:"拉珠响了一声，窗上剩下一颗迟到的星。",paper:["吊灯","收灯的手"],layers:[{z:96,pieces:lampFrame},{z:81,pieces:shade},{z:64,pieces:pull}]}
  ];
})();
