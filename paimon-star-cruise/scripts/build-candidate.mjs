import assert from 'node:assert/strict';
import {execFileSync} from 'node:child_process';
import {createHash} from 'node:crypto';
import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {createRequire} from 'node:module';
import {parseArgs} from 'node:util';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const upstream = path.resolve(process.env.MILIASTRA_MCP_REPO || path.join(root, 'work/deps/real-mcp'));
const pinned = 'bcc75795ebf17271612332fc81645336686bd94c';
assert.equal(execFileSync('git', ['rev-parse','HEAD'], {cwd:upstream, encoding:'utf8'}).trim(), pinned,
  'Use python scripts/build-candidate-setup.py for the pinned GIL toolchain');
const requireMcp = createRequire(path.join(upstream, 'package.json'));
const {Client} = requireMcp('@modelcontextprotocol/sdk/client/index.js');
const {StdioClientTransport} = requireMcp('@modelcontextprotocol/sdk/client/stdio.js');

const {values} = parseArgs({options:{base:{type:'string'}}});
const fixture = path.join(upstream, 'tests/fixtures/editor-2026-10-13-handui.gil');
const base = path.resolve(values.base || fixture);
const checksum = bytes => createHash('sha256').update(bytes).digest('hex');
const hashFile = file => checksum(fs.readFileSync(file));
const relative = file => path.relative(root,file).split(path.sep).join('/');
const json = (file,data) => fs.writeFileSync(file, JSON.stringify(data,null,2)+'\n');
const baseHash = hashFile(base);
if (!values.base) assert.equal(baseHash,'262f2c7832ff27d4bb49ab47e3c93e46d5c0121e263c4b89ba1e4231e53097c0');

const project = path.join(root, 'assets/project.save.json');
const projectHash = hashFile(project);
const data = JSON.parse(fs.readFileSync(project, 'utf8'));
assert.equal(data.format,'qxqy-simulator-save');
assert.equal(data.version,4);
assert.equal(data.assets.scripts.length,1);
const source = data.assets.scripts[0].source;
assert.equal(source,fs.readFileSync(path.join(root,'exports/element-flight.lua'),'utf8'));
for (const signal of ['EV_win','EV_lose']) {
  assert.ok(source.includes(signal), 'Missing terminal signal '+signal);
}
const holder = data.assets.server.root;
assert.equal(holder.children.length,1,'Expected one script canvas');
const canvas = holder.children[0];
assert.equal(canvas.kind,'container');
function reverseLayers(node) {
  if (!node.children) return;
  node.children.reverse();
  node.children.forEach(reverseLayers);
}
reverseLayers(canvas);
function hierarchy(node) {
  return {name:node.name, children:(node.children || []).map(hierarchy)};
}
function findControl(node,name) {
  if (node.name === name) return node;
  for (const child of node.children || []) {
    const match = findControl(child,name);
    if (match) return match;
  }
}
function childCount(node) {
  return (node.children || []).reduce((total,child)=>total+1+childCount(child),0);
}

const workBase = path.join(root,'work/candidates');
fs.mkdirSync(workBase,{recursive:true});
const sandbox = fs.mkdtempSync(path.join(workBase,'rebuild-'));
let mapPath = path.join(sandbox,'base.gil');
fs.copyFileSync(base,mapPath,fs.constants.COPYFILE_EXCL);
const importFile = path.join(sandbox,'import.save.json');
json(importFile,data);
const rawEvidence = path.join(sandbox,'mcp');
fs.mkdirSync(rawEvidence);
const client = new Client({name:'paimon-candidate-builder',version:'1.0.0'});
const transport = new StdioClientTransport({
  command:process.execPath, args:[path.join(upstream,'src/server.mjs')], cwd:upstream, stderr:'pipe',
  env:{...process.env, MILIASTRA_WORKSPACE:sandbox, MILIASTRA_ALLOW_LIVE_WRITE:'0'}
});
let request = 0;
async function call(name,args) {
  const res = await client.callTool({name,arguments:args},undefined,{timeout:120000});
  const output = res.structuredContent ?? res.content;
  json(path.join(rawEvidence,String(++request).padStart(2,'0')+'-'+name+'.json'),{name,arguments:args,result:output});
  if (res.isError || output.error || output.failed) {
    throw new Error(name+' failed: '+JSON.stringify(output.error ?? output.failed ?? output).slice(0,2500));
  }
  return output;
}
async function change(name,extra) {
  const out = await call(name,{mapPath,...extra});
  assert.ok(out.mapPath && path.resolve(out.mapPath).startsWith(sandbox+path.sep),
    name+' returned a path outside the scratch workspace');
  mapPath = out.mapPath;
  return out;
}
function settlement(graph, hud) {
  const hide = hud.map(id=>'    f.modifyUiControlStatusWithinTheInterfaceLayout(player,'+id+'n,UIControlGroupStatus.Off);');
  return [
    '/// <reference types="genshin-ts" />',
    "import { g } from 'genshin-ts/runtime/core'",
    "import { SettlementStatus, UIControlGroupStatus } from 'genshin-ts/definitions/enum'",
    "g.server({id:"+graph.graphId+",name:"+JSON.stringify(graph.name)+"})",
    ".on('whenEntityIsCreated',(evt,f)=>{",
    "  f.printString('EV_STAGE_READY');",
    ...(hide.length?['  for(const player of f.getListOfPlayerEntitiesOnTheField()){',...hide,'  }']:[]),
    '})',
    ...[['EV_win','Victory'],['EV_lose','Defeat']].flatMap(([signal,status])=>[
      ".onSignal('"+signal+"',(evt,f)=>{",
      "  f.printString('"+signal+"');",
      '  for(const player of f.getListOfPlayerEntitiesOnTheField()){',
      '    f.setPlayerSettlementSuccessStatus(player,SettlementStatus.'+status+');',
      '  }',
      '  f.settleStage();',
      '})'
    ])
  ].join('\n')+'\n';
}
await client.connect(transport);
try {
  const available=(await client.listTools()).tools.map(tool=>tool.name);
  json(path.join(rawEvidence,'tools.json'),available);
  for(const name of ['workflow','platform-rules']){
    const reply=await client.readResource({uri:'miliastra://'+name});
    fs.writeFileSync(path.join(rawEvidence,name+'.md'),reply.contents[0].text);
  }
  const pre=await call('inspect_map',{mapPath});
  const priorScripts=await call('scene_list_client_scripts',{mapPath});
  assert.equal(pre.graphs.length,0,'Expected an empty base map');
  assert.equal(priorScripts.scripts.length,0,'Expected no pre-existing client script');
  const layouts=await call('scene_list_interface',{mapPath});
  const fixtureHud=values.base?[]:layouts.layouts.flatMap(l=>l.controls).filter(c=>c.kind!=='builtIn').map(c=>c.id);
  for(const name of ['EV_win','EV_lose']) await change('scene_add_signal',{name});
  await change('scene_set_player_count',{min:1,max:1});
  const imported=await change('scene_import_simulator',{save:importFile});
  const graph=await change('scene_add_graph',{name:'ElementFlightStage'});
  assert.equal(graph.attachedTo,'stage');
  const code=settlement(graph,fixtureHud);
  const compiled=await change('write_graphs',{graphs:[{graphId:graph.graphId,code}]});
  assert.equal(compiled.written.length,1);
  const check=await call('scene_check_client',{mapPath});
  assert.equal(check.errors,0,JSON.stringify(check.problems));
  const inspect=await call('inspect_map',{mapPath});
  const stage=inspect.graphs.find(g=>g.id===graph.graphId && g.name===graph.name);
  assert.ok(stage && stage.nodeCount>=6,'Compiled settlement graph missing');
  assert.deepEqual(stage.signalReferences.filter(ref=>ref.role==='monitor').map(ref=>ref.name).sort(), ['EV_lose','EV_win']);
  const scripts=(await call('scene_list_client_scripts',{mapPath,includeSource:true})).scripts;
  assert.equal(scripts.length,1);
  assert.equal(scripts[0].source,source,'GIL readback differs from the authored Lua');
  const interfaces=(await call('scene_list_interface',{mapPath})).clientInterfaces;
  const ui=interfaces.find(item=>item.name===holder.name);
  assert.ok(ui,'Expected the imported interface');
  assert.ok(ui.root.scripts.includes(scripts[0].name),'Game script did not attach to the root');
  assert.deepEqual(ui.root.children.map(hierarchy),canvas.children.map(hierarchy),
    'GIL control names or nested drawing order differ from adapted source');
  const paimonParts = {};
  for (const name of ['PaimonPortrait','Player']) {
    const group = findControl(ui.root,name);
    assert.ok(group && group.children?.length, 'Paimon container missing: '+name);
    paimonParts[name] = childCount(group);
  }
  assert.equal(hashFile(base),baseHash,'Input map was modified');
  assert.equal(hashFile(project),projectHash,'Authoring source changed during build');
  const sha256=hashFile(mapPath);
  const out=path.join(root,'exports/candidate',sha256.slice(0,16));
  fs.mkdirSync(out,{recursive:true});
  const gil=path.join(out,'element-flight.gil');
  if(!fs.existsSync(gil))fs.copyFileSync(mapPath,gil,fs.constants.COPYFILE_EXCL);
  assert.equal(hashFile(gil),sha256);
  fs.writeFileSync(path.join(out,'stage.ts'),code);
  const logs=path.join(root,'evidence','gil-'+sha256.slice(0,16));
  fs.cpSync(rawEvidence,logs,{recursive:true});
  const manifest={
    built_at:new Date().toISOString(),file:relative(gil),bytes:fs.statSync(gil).size,sha256,
    source_project:relative(project),source_project_sha256:projectHash,lua_sha256:checksum(source),
    base:{kind:values.base?'operator-supplied-copy':'pinned-upstream-editor-fixture',sha256:baseHash,unchanged:true},
    upstream:{commit:pinned,tools:available.length,live_write:false,transport:'cloud-local-stdio'},
    verification:{lua_errors:check.errors,lua_warnings:check.warnings,problems:check.problems,
      game_controls:childCount(ui.root),paimon_parts:paimonParts,nested_layer_order_readback:true,lua_byte_readback:true,
      stage_graph_id:graph.graphId,stage_graph_name:graph.name,stage_graph_nodes:stage.nodeCount,hidden_fixture_controls:fixtureHud,
      official_editor_load:'not_run',official_game_playtest:'not_run',published:'no'},
    import_notes:imported.notes,evidence:relative(logs)
  };
  json(path.join(out,'manifest.json'),manifest);
  json(path.join(root,'exports/candidate-build.json'),manifest);
  console.log(JSON.stringify(manifest,null,2));
} finally {
  await client.close();
}
