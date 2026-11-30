import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, existsSync } from 'node:fs';
import { createRequire } from 'node:module';
import { resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
const root=resolve(fileURLToPath(new URL('..',import.meta.url)));
let fengari;
for(const base of [root,process.env.MILIASTRA_SIM_RUNTIME,resolve(root,'../runtime-simulator')].filter(Boolean)){
  try {fengari=createRequire(resolve(base,'package.json'))('fengari');break;} catch{}
}
if(!fengari)throw Error('Missing fengari: run npm ci in project root.');
const {lua,lauxlib,lualib,to_luastring,to_jsstring}=fengari;
const core=readFileSync(resolve(root,'src/game-core.lua'),'utf8');
function runLua(body){
  const L=lauxlib.luaL_newstate();lualib.luaL_openlibs(L);
  try{
    const status=lauxlib.luaL_dostring(L,to_luastring(core+'\n'+body));
    assert.equal(status,lua.LUA_OK,status===lua.LUA_OK?'':to_jsstring(lua.lua_tostring(L,-1)));
  }finally{lua.lua_close(L);}
}
function check(name,body){test(name,()=>runLua(body));}
check('Ready state waits for an explicit start; no early spawns',`
local s=Game.new();for i=1,300 do Game.step(s,1/60) end
assert(s.phase=='ready' and s.time==0 and s.spawned==0)
assert(Game.input(s,'start',true));assert(s.phase=='running')
`);
check('Movement clamps arena bounds; opposing inputs cancel and diagonal speed normalizes',`
local s=Game.new();Game.input(s,'start',true);Game.input(s,'right',true)
Game.step(s,0.2);assert(math.abs(s.x-380)<0.01)
Game.input(s,'left',true);Game.step(s,0.2);assert(math.abs(s.x-380)<0.01)
Game.input(s,'left',false);Game.input(s,'up',true)
local x,y=s.x,s.y;Game.step(s,0.1)
assert(math.abs(math.sqrt((s.x-x)^2+(s.y-y)^2)-30)<0.01)
for i=1,20 do Game.step(s,0.25) end
assert(s.x<=620 and s.y<=575)
`);
check('Both bullet elements use the selected element at firing time',`
local s=Game.new();Game.input(s,'start',true);Game.input(s,'fire',true)
Game.step(s,1/60);assert(s.bullets[1].element=='pyro')
Game.input(s,'switch',true);for i=1,15 do Game.step(s,1/60) end
assert(s.bullets[#s.bullets].element=='cryo' and s.bullets[1].element=='pyro')
`);
check('Two enemy classes spawn with distinct armor, health and speed',`
local s=Game.new();Game.input(s,'start',true)
for i=1,140 do Game.step(s,1/60) end
assert(s.enemies[1].kind=='scout' and s.enemies[2].kind=='armored')
assert(s.enemies[2].armored and s.enemies[1].speed>s.enemies[2].speed)
`);
check('Melt changes damage and removes armor; same-element hits do not react',`
local function fixture(aura)
 local s=Game.new();Game.input(s,'start',true);s.nextSpawn=100
 s.enemies={{id=1,kind='armored',x=320,y=220,hp=8,armored=true,speed=0,aura=aura,auraTime=3,radius=25}}
 s.bullets={{x=320,y=190,element='cryo'}};return s
end
local same=fixture('cryo');Game.step(same,1/60)
assert(same.reactions==0 and same.enemies[1].hp==7 and same.enemies[1].armored)
local mix=fixture('pyro');Game.step(mix,1/60)
assert(mix.reactions==1 and mix.enemies[1].hp==3 and not mix.enemies[1].armored)
assert(mix.enemies[1].aura==nil)
`);
check('Expired elemental aura does not cause a late reaction',`
local s=Game.new();Game.input(s,'start',true);s.nextSpawn=100
s.enemies={{id=1,kind='armored',x=320,y=220,hp=8,armored=true,speed=0,aura='pyro',auraTime=0.001,radius=25}}
s.bullets={{x=320,y=190,element='cryo'}};Game.step(s,1/60)
assert(s.reactions==0 and s.enemies[1].hp==7)
`);
check('Pause freezes world and resumes with held inputs',`
local s=Game.new();Game.input(s,'start',true);Game.input(s,'right',true)
Game.step(s,0.1);local x,t=s.x,s.time
Game.input(s,'pause',true);for i=1,60 do Game.step(s,1/60) end
assert(s.phase=='paused' and s.time==t and s.x==x)
Game.input(s,'pause',true);Game.step(s,0.1);assert(s.x>x and s.time>t)
`);
check('No shooting results in a deterministic defeat; final state is frozen',`
local s=Game.new();Game.input(s,'start',true)
for i=1,2400 do Game.step(s,1/60) end
assert(s.phase=='defeat' and s.hp==0 and s.kills==0)
local t=s.time;Game.step(s,0.2);assert(s.time==t)
`);
check('Legal control replay clears all 12 enemies and triggers melt',`
local s=Game.new();Game.input(s,'start',true);Game.input(s,'fire',true)
for i=1,3600 do
 local target=nil;for _,e in ipairs(s.enemies) do if target==nil or e.y<target.y then target=e end end
 Game.input(s,'left',target~=nil and s.x>target.x+4)
 Game.input(s,'right',target~=nil and s.x<target.x-4)
 if i%15==0 then Game.input(s,'switch',true) end
 Game.step(s,1/60)
 if s.phase=='victory' then break end
end
assert(s.phase=='victory','actual '..s.phase..' kills='..s.kills..' missed='..s.missed)
assert(s.kills==12 and s.reactions>0 and s.hp==3)
`);
check('Restart clears bullets, enemies, held input, score and timers',`
local s=Game.new();Game.input(s,'start',true);Game.input(s,'fire',true)
for i=1,160 do Game.step(s,1/60) end
assert(#s.bullets>0 and #s.enemies>0)
Game.input(s,'restart',true)
assert(s.phase=='ready' and s.time==0 and s.hp==3 and s.kills==0 and s.spawned==0)
assert(#s.bullets==0 and #s.enemies==0 and not s.inputs.fire)
Game.input(s,'start',true);Game.step(s,0.1);assert(s.phase=='running')
`);
check('Malformed input, NaN and infinity are rejected without changing the world',`
local s=Game.new();Game.input(s,'start',true)
for _,dt in ipairs({-1,math.huge,-math.huge,0/0,'0.1',false}) do assert(not Game.step(s,dt)) end
assert(not Game.input(s,'teleport',true));assert(not Game.input(s,'left',123))
assert(s.time==0 and s.x==320 and s.hp==3)
`);
check('Long stalled frames are bounded to 250ms; projectiles remain bounded',`
local s=Game.new();Game.input(s,'start',true);Game.input(s,'fire',true)
Game.step(s,100);assert(math.abs(s.time-0.25)<0.0001)
for i=1,1800 do Game.step(s,1/60);assert(#s.bullets<=32 and #s.enemies<=12) end
`);
check('Identical input timelines produce identical rule state',`
local a,b=Game.new(),Game.new()
for _,s in ipairs({a,b}) do Game.input(s,'start',true);Game.input(s,'fire',true) end
for i=1,900 do
 for _,s in ipairs({a,b}) do
  if i%31==0 then Game.input(s,'switch',true) end
  Game.input(s,'right',i%120<60);Game.input(s,'left',i%120>=60);Game.step(s,1/60)
 end
end
assert(a.time==b.time and a.x==b.x and a.hp==b.hp and a.kills==b.kills and a.reactions==b.reactions)
`);
test('Build embeds the exact source used by unit tests',()=>{
 const bundle=readFileSync(resolve(root,'exports/element-flight.lua'),'utf8');
 const project=JSON.parse(readFileSync(resolve(root,'assets/project.save.json'),'utf8'));
 assert.ok(bundle.includes(core));assert.equal(project.assets.scripts[0].source,bundle);
 assert.equal(project.assets.scripts[0].controlId,project.assets.server.root.children[0].id);
});
