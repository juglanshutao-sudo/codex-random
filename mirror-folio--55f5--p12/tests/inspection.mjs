import assert from 'node:assert/strict';
import {trace,inspectContact} from '../engine.mjs';
const square=[[-1,-1],[1,-1],[1,1],[-1,1]];
const axial=trace(square,[0,0],[1,0],6);
assert.deepEqual(inspectContact(axial,0),{kind:'empty'});
assert.equal(inspectContact(axial,1).returnTo,undefined);
assert.equal(inspectContact(axial,2).returnTo,undefined);
assert.deepEqual(inspectContact(axial,6).returnTo,{index:4,span:2,positionError:0,headingError:0});
for(const [field,value] of [['edge',2],['point',[1,.001]],['direction',[0,1]]]){
  const synthetic=structuredClone(axial);
  synthetic.events.length=3;
  synthetic.events[2][field]=value;
  assert.equal(inspectContact(synthetic,3).returnTo,undefined);
}
const corner=trace(square,[0,0],[1,1],6);
assert.equal(inspectContact(corner,6).kind,'vertex');
assert.equal(inspectContact(corner,6).index,1);
console.log('Passed empty, first hit, exact two-contact return, wrong-edge/position/direction rejections and terminal handling.');
