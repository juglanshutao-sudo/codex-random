import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFile,writeFile,mkdir,rename} from 'node:fs/promises';
import {join} from 'node:path';
import {root,Simulator} from './simulator-client.mjs';

const sourcePath='assets/project.save.json';
const hash = bytes => createHash('sha256').update(bytes).digest('hex');
const file = path => join(root,path);
const checksum = async path => hash(await readFile(file(path)));
const sourceHash = await checksum(sourcePath);
await Promise.all(['work','evidence','exports'].map(dir=>mkdir(file(dir),{recursive:true})));
const archive='evidence/simulator-transcript.jsonl.gz';
const client=new Simulator(file('work/simulator-transcript.tmp.gz'));
const report={source:{path:sourcePath,sha256:sourceHash},startedAt:new Date().toISOString(),transport:'cloud-local-stdio',checks:[],screenshots:[],status:'running',officialGameTested:false};
const elements={pyro:'火',cryo:'冰',hydro:'水',electro:'雷',anemo:'风',geo:'岩',dendro:'草'};
let handle;
function record(name, detail) {report.checks.push({name,detail:detail??true}); console.log('PASS',name);}
function controls(snap) {
  const all=new Map();
  function add(n) {all.set(n.name,n);for(const child of n.children??[])add(child);}
  for(const n of snap.tree??[])add(n);
  return all;
}
function nodes(snap,re){return [...controls(snap).values()].filter(n=>re.test(n.name)&&n.visible&&n.activeInHierarchy);}
function state(snap){
  const label=controls(snap).get('StateLabel')?.text??'';
  const m=label.match(/(ready|running|paused|victory|defeat)\s*\|\s*x=(-?[\d.]+)\s+y=(-?[\d.]+)\s*\|\s*HP=([\d.]+)\s*\|\s*K=(\d+)\s*\|\s*R=(\d+)/);
  assert.ok(m,`StateLabel not readable: ${label}; runtime logs: ${JSON.stringify(snap.logs).slice(-1400)}`);
  return {phase:m[1],x:+m[2],y:+m[3],hp:+m[4],kills:+m[5],reactions:+m[6]};
}
const play=(action,args={})=>client.call('qxqy_studio_play',{handle,action,args});
const step=(dt,inspect=true)=>play('step',inspect?{dt,inspect:true}:{dt,light:true});
const get=()=>play('get',{inspect:true});
const click=name=>play('click',{name,light:true});
const key=name=>play('key',{key:`Keyboard${name}`,light:true});
async function restart(){await click('RestartButton');await step(1/60,false);}
async function start(){await click('StartButton');return step(1/60);}
async function select(element){await click(`Element_${element}Button`);}
async function shot(element){await select(element);await key('NormalAttackKeyDown');await step(1/60,false);await key('NormalAttackKeyUp');}
async function until(predicate,label,limit=16,dt=0.08){
  let snap;
  for(let i=0;i<limit;i++){snap=await step(dt);if(predicate(snap))return snap;}
  throw new Error(`Timed out waiting for ${label}; state ${JSON.stringify(state(snap))}, logs ${JSON.stringify(snap.logs).slice(-2600)}`);
}
const logContains=(s,text)=>s.logs?.some(row=>row.text?.includes(text));
const hasLabel=(s,label)=>nodes(s,/^Melt\d+$/).some(n=>n.text===label);
async function screenshot(name){
  const result=await client.raw('qxqy_studio_play_screenshot',{handle});
  const image=result.content.find(c=>c.type==='image'&&c.mimeType==='image/png');
  assert.ok(image,`missing PNG for ${name}`);
  const bytes=Buffer.from(image.data,'base64');assert.equal(bytes.subarray(1,4).toString(),'PNG');
  const path=`evidence/simulator-${name}.png`;await writeFile(file(path),bytes);
  const meta=result.structuredContent??JSON.parse(result.content.find(x=>x.type==='text').text);
  report.screenshots.push({path,sha256:hash(bytes),bytes:bytes.length,width:bytes.readUInt32BE(16),height:bytes.readUInt32BE(20),assetWarnings:meta.assetWarnings??[]});
  assert.deepEqual(meta.assetWarnings??[],[],`missing screenshot assets for ${name}`);
}

// Paint contains the world transform used by the renderer. Tree boxes alone
// do not account for a scaled HUD parent on touch devices.
function visibleCenter(snap,name){
  const item=snap.paint.find(control=>control.name===name);
  assert.ok(item,`${snap.canvasId}: ${name} is not drawn`);
  const {a,b,c,d,tx:x,ty:y}=item.matrix;
  const halfWidth=(Math.abs(a)*item.sourceWidth+Math.abs(c)*item.sourceHeight)/2;
  const halfHeight=(Math.abs(b)*item.sourceWidth+Math.abs(d)*item.sourceHeight)/2;
  assert.ok(halfWidth>0 && halfHeight>0 && x-halfWidth>=-0.01 && y-halfHeight>=-0.01 &&
    x+halfWidth<=snap.canvasWidth+0.01 && y+halfHeight<=snap.canvasHeight+0.01,
    `${snap.canvasId}: ${name} at (${x},${y}) with half-size (${halfWidth},${halfHeight}) is clipped`);
  return {x,y};
}

async function touchAt(snap,name,type){
  await play('pointer',{type,...visibleCenter(snap,name),light:true});
}

async function clickBriefingAction(phase){
  const before=await play('get',{inspect:true,paint:true});
  assert.equal(state(before).phase,phase);
  await touchAt(before,'StartLabel','click');
  const after=state(await step(1/60));
  assert.equal(after.phase,'running',`central action from ${phase}`);
  if(phase==='paused'){
    assert.deepEqual(after,{...state(before),phase:'running'});
  }else{
    assert.deepEqual(after,initialState);
  }
  record('central_action_from_'+phase);
}

async function verifyTouchCanvas(canvasId){
  const inspected={inspect:true,paint:true};
  let snap=await play('device',{canvasId,...inspected});
  assert.equal(snap.canvasId,canvasId);
  assert.equal(state(snap).phase,'ready');
  await touchAt(snap,'StartLabel','click');
  snap=await play('step',{dt:1/60,...inspected});
  assert.equal(state(snap).phase,'running');
  if(canvasId==='mobile-16-9')record('mobile_canvas_start');
  for(const name of ['HealthFill','HealthText','Element','FireGlyph','LeftArrow','RightArrow','UpArrow','DownArrow']){
    visibleCenter(snap,name);
  }

  // Start with a non-default selection so the fire selector must also respond.
  for(const id of ['cryo','hydro','electro','anemo','geo','dendro','pyro']){
    await touchAt(snap,`Element_${id}Icon`,'click');
    snap=await play('step',{dt:1/60,...inspected});
    const selector=snap.paint.filter(n=>/^Element_.*Selected$/.test(n.name)).map(n=>n.name);
    assert.deepEqual(selector,[`Element_${id}Selected`]);
    visibleCenter(snap,selector[0]);
    assert.ok(controls(snap).get('Element').text.includes(elements[id]),`${canvasId}: ${id} choice`);
  }

  await touchAt(snap,'FireGlyph','down');
  snap=await play('step',{dt:1/60,...inspected});
  await touchAt(snap,'FireGlyph','up');
  assert.ok(nodes(snap,/^Bullet\d+$/).length,`${canvasId}: touch did not fire`);
  const x=state(snap).x;
  await touchAt(snap,'LeftArrow','down');
  snap=await play('step',{dt:0.08,...inspected});
  await touchAt(snap,'LeftArrow','up');
  assert.ok(state(snap).x<x,`${canvasId}: touch did not move the player`);
  const shotName=canvasId==='mobile-16-9'?'mobile':canvasId;
  await screenshot(shotName);
  record('touch_hud_and_pointer_actions_'+canvasId,{width:snap.canvasWidth,height:snap.canvasHeight,
    elements:Object.keys(elements),screenshot:`evidence/simulator-${shotName}.png`});
}

let initialState;
try {
  report.server=(await client.initialize()).serverInfo;
  const listed=await client.request('tools/list');report.tools=listed.tools.map(x=>x.name);
  assert.equal(report.server.version,'0.6.1');assert.ok(report.tools.includes('qxqy_studio_play_screenshot'));
  record('stdio_handshake',report.tools.length);
  ({handle}=await client.call('qxqy_project_open',{path:sourcePath}));
  let snap=await play('start',{clockMode:'manual',canvasId:'pc-16-9',fps:60,inspect:true});
  assert.equal(snap.mountError,null);assert.equal(state(snap).phase,'ready');
  const tree=controls(snap);
  for(const name of ['Player','PaimonPortrait']) assert.ok(tree.get(name)?.children?.length>20,`Paimon ${name}`);
  record('ready_and_paimon_native_controls');await screenshot('ready');
  snap=await start();initialState=state(snap);assert.equal(initialState.phase,'running');record('start_with_game_button');
  await key('MoveLeftKeyDown');snap=await step(0.25);await key('MoveLeftKeyUp');assert.ok(state(snap).x<300);record('keyboard_movement');
  await click('PauseButton'); snap=await step(0.1);assert.equal(state(snap).phase,'paused');
  const frozenState=state(snap);assert.deepEqual(state(await step(0.5)),frozenState);
  await click('PauseButton');assert.equal(state(await step(1/60)).phase,'running');record('pause_and_resume');
  await click('PauseButton');await step(1/60,false);await clickBriefingAction('paused');
  for(const [id,name] of Object.entries(elements)) {
    await select(id);snap=await step(1/60);assert.ok(controls(snap).get('Element').text.includes(name),`selection ${id}`);
  }
  record('seven_native_element_selectors',Object.keys(elements));
  await restart();assert.equal(state(await get()).phase,'ready');await start();
  snap=await until(s=>state(s).phase==='defeat','defeat',35,0.5);
  assert.equal(state(snap).kills,0);record('no_fire_defeat',state(snap));
  assert.equal(snap.server.inbound.filter(e=>e.name==='EV_lose').length,1);record('defeat_settlement_signal_received');await screenshot('defeat');
  await clickBriefingAction('defeat');

  await restart();snap=await start();assert.equal(state(snap).hp,3000);assert.equal(state(snap).reactions,0);
  record('restart_resets_round');
  await shot('pyro');await until(s=>nodes(s,/^Aura\d+$/).some(n=>n.imageId===103009),'Pyro aura');
  await shot('electro');snap=await until(s=>hasLabel(s,'超载'),'Overloaded');
  assert.ok(state(snap).kills>=1);assert.ok(nodes(snap,/^Damage\d+$/).some(n=>Number(n.text)>1000));
  record('overload_projectiles_and_actual_damage',state(snap));await screenshot('overload');
  // The transformative hit is the largest damage event in this two-shot encounter.
  const hits=nodes(snap,/^Damage\d+$/).sort((a,b)=>Number(b.text)-Number(a.text));
  assert.ok(hits.length>=2 && Number(hits[0].text)>Number(hits[1].text),'missing separate overload and normal hits');
  const normalSize=Math.max(...hits.slice(1).map(n=>n.fontSize));
  assert.ok(hits[0].fontSize>=normalSize*1.2,'overload damage needs visible emphasis over normal hits');
  record('overload_damage_typography',{primarySize:hits[0].fontSize,normalSize});
  await restart();await start();await shot('hydro');await until(s=>nodes(s,/^Aura\d+$/).some(n=>n.imageId===103013),'Hydro aura');
  await shot('cryo');snap=await until(s=>hasLabel(s,'冻结')&&nodes(s,/^Frozen\d+$/).length,'Frozen');
  const stopped=nodes(snap,/^Enemy\d+$/)[0].anchoredPositionY;
  assert.equal(nodes(await step(0.2),/^Enemy\d+$/)[0].anchoredPositionY,stopped);
  record('freeze_stops_enemy_motion');await screenshot('freeze');
  await restart();await start();await shot('dendro');await until(s=>nodes(s,/^Aura\d+$/).some(n=>n.imageId===103011),'Dendro aura');
  await shot('hydro');snap=await until(s=>hasLabel(s,'绽放')&&nodes(s,/^Core\d+$/).length,'visible Bloom core');
  record('bloom_spawns_core');await screenshot('bloom');
  // The first enemy can descend in front of its core. Keep firing through the lane
  // so the next projectile reaches the seed and the seeker acquires a live target.
  await select('electro');await key('NormalAttackKeyDown');
  snap=await until(s=>logContains(s,'EV_HIT dendro hyperbloom'),'Hyperbloom impact',60,0.06);
  await key('NormalAttackKeyUp');
  assert.equal(nodes(snap,/^Core\d+$/).length,0);record('hyperbloom_consumes_core_and_hits_enemy');await screenshot('hyperbloom');

  await restart();snap=await start();await key('NormalAttackKeyDown');
  let direction='',meltSeen=false;
  for(let i=0;i<210&&state(snap).phase==='running';i++) {
    const enemy=nodes(snap,/^Enemy\d+$/).sort((a,b)=>a.anchoredPositionY-b.anchoredPositionY)[0];
    const player=controls(snap).get('Player');
    const dx=enemy?enemy.anchoredPositionX-player.anchoredPositionX:0;
    const want=Math.abs(dx)>4?(dx<0?'Left':'Right'):'';
    if(direction!==want){if(direction)await key(`Move${direction}KeyUp`);if(want)await key(`Move${want}KeyDown`);direction=want;}
    await select(i%2===0?'pyro':'cryo');
    snap=await step(want?Math.max(0.02,Math.min(0.24,Math.abs(dx)/320)):0.24);
    if(!meltSeen&&hasLabel(snap,'融化')){meltSeen=true;await screenshot('melt');}
  }
  assert.equal(state(snap).phase,'victory',JSON.stringify(state(snap)));assert.equal(state(snap).kills,12);
  assert.equal(snap.server.inbound.filter(e=>e.name==='EV_win').length,1);record('victory_settlement_signal_received');
  assert.deepEqual(snap.logs.filter(e=>e.level==='error'),[]);record('no_lua_runtime_errors_in_full_round');
  assert.ok(meltSeen,'must observe Melt while playing');report.victory=state(snap);record('twelve_kills_and_melt_victory',report.victory);await screenshot('victory');
  await clickBriefingAction('victory');
  for(const canvasId of ['mobile-16-9','mobile-19.5-9','mobile-4-3'])await verifyTouchCanvas(canvasId);
  await play('stop');
  const gia=await client.call('qxqy_studio_export',{handle,action:'export',args:{format:'gia-combined'}});
  const bytes=Buffer.from(gia.data,'base64');assert.ok(bytes.length>4096);const sha=hash(bytes);
  const path=`exports/element-flight-${sourceHash.slice(0,12)}-${sha.slice(0,12)}.gia`;
  assert.equal(await checksum(sourcePath),sourceHash,'Source changed during verification');
  await writeFile(file(path),bytes);report.gia={path,bytes:bytes.length,sha256:sha,warnings:gia.warnings??[],officialImportTested:false};record('combined_component_export',sha);
  report.status='passed';
} catch(err) {report.status='failed';report.error=String(err.stack??err);console.error(report.error);process.exitCode=1;}
finally {
  await client.close();report.finishedAt=new Date().toISOString();report.mcpRequestCount=client.id;
  await rename(file('work/simulator-transcript.tmp.gz'),file(archive));report.archive={path:archive,sha256:await checksum(archive),format:'gzip-jsonl-request-and-response'};
  await writeFile(file('evidence/simulator-report.json'),JSON.stringify(report,null,2)+'\n');
  console.log(JSON.stringify({status:report.status,checks:report.checks.length,requests:client.id,source:sourceHash,screenshots:report.screenshots.length}));
}
