// Compare the production print path with a denser independent coverage integral.
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const Ink = require("../engine.js");
const recipe = JSON.parse(fs.readFileSync(path.join(__dirname,"../evidence/tide.ink.json")));
const operations = Ink.parseRecipe(recipe).steps.map(Ink.prepare);
const width=1350, height=900;
const center=new Uint8ClampedArray(width*height*4);
const print=new Uint8ClampedArray(center.length);
const reference=new Uint8ClampedArray(3);
const regions = [[390,290],[760,410],[455,525]];
const side=96, referenceGrid=8;
let edgeCount=0, interiorChanges=0, centerSquared=0, printSquared=0;
for (const [left,top] of regions) {
  Ink.renderRows(operations,width,height,center,top,top+side);
  Ink.renderRows(operations,width,height,print,top,top+side,2);
  for (let y=top;y<top+side;y++) for (let x=left;x<left+side;x++) {
    let first, boundary=false, sums=[0,0,0];
    for (let j=0;j<referenceGrid;j++) for (let i=0;i<referenceGrid;i++) {
      const px=(x+(i+0.5)/referenceGrid)/width*Ink.WIDTH;
      const py=(y+(j+0.5)/referenceGrid)/height*Ink.HEIGHT;
      const ink=Ink.pigment(operations,px,py);
      if(first===undefined)first=ink;
      if(ink!==first)boundary=true;
      sums[0]+=ink>>>16; sums[1]+=(ink>>>8)&255; sums[2]+=ink&255;
    }
    const index=4*(y*width+x);
    const grain = Ink.grainAt((x+.5)*(Ink.WIDTH/width)*2,(y+.5)*(Ink.HEIGHT/height)*2);
    for(let channel=0;channel<3;channel++) {
      reference[channel]=sums[channel]/(referenceGrid**2)+grain;
      centerSquared+=(center[index+channel]-reference[channel])**2;
      printSquared+=(print[index+channel]-reference[channel])**2;
    }
    if(boundary)edgeCount++;
    else if(print[index]!==center[index] || print[index+1]!==center[index+1] || print[index+2]!==center[index+2])interiorChanges++;
  }
}
const pixels=regions.length*side*side;
const rmse=value => Math.sqrt(value/(3*pixels));
const centerRMSE=rmse(centerSquared), printRMSE=rmse(printSquared);
assert.ok(edgeCount>500 && printRMSE<centerRMSE*.7);
console.log(JSON.stringify({
  fixture:"潮眼 24 steps; all crops in final print pixel coordinates",
  dimensions:[width,height],cropOrigins:regions,cropSide:side,pixels,referenceSamplesPerPixel:referenceGrid**2,
  referenceBoundaryPixels:edgeCount,centerRMSE,printRMSE,rmseReduction:1-printRMSE/centerRMSE,
  nonBoundaryPixelsDifferingFromCenter:interiorChanges
},null,2));
