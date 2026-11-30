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
const core=['combat.lua','game-core.lua'].map(f=>readFileSync(resolve(root,'src',f),'utf8')).join('\n');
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
check('Melt amplifies damage without removing armor; reverse Melt preserves residual Pyro',`
local function fixture(aura)
 local s=Game.new();Game.input(s,'start',true);s.nextSpawn=100
 Game.config.stats.critRate=0
 s.enemies={{id=1,kind='armored',x=320,y=220,hp=2000,maxHP=2000,level=90,resistance=0.3,
   armored=true,speed=0,aura=aura,gauge=0.8,radius=25}}
 s.bullets={{x=320,y=190,element='cryo'}};return s
end
local same=fixture('cryo');Game.step(same,1/60)
assert(same.reactions==0 and same.enemies[1].hp==1720 and same.enemies[1].armored)
local mix=fixture('pyro');Game.step(mix,1/60)
assert(mix.reactions==1 and mix.enemies[1].hp==1580 and mix.enemies[1].armored)
assert(mix.enemies[1].aura=='pyro' and mix.enemies[1].gauge>0.29)
assert(mix.damageNumbers[1].amount==420 and mix.damageNumbers[1].melt)
`);
check('Expired elemental aura does not cause a late reaction',`
local s=Game.new();Game.input(s,'start',true);s.nextSpawn=100
Game.config.stats.critRate=0
s.enemies={{id=1,kind='armored',x=320,y=220,hp=2000,maxHP=2000,level=90,resistance=0.3,
  armored=true,speed=0,aura='pyro',gauge=0.00001,radius=25}}
s.bullets={{x=320,y=190,element='cryo'}};Game.step(s,1/60)
assert(s.reactions==0 and s.enemies[1].hp==1720)
assert(s.enemies[1].aura=='cryo')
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
check('Legal element-switching replay clears all 12 enemies and triggers reactions',`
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
assert(s.kills==12 and s.reactions>0 and s.hp==3000)
`);
check('Restart clears bullets, enemies, held input, score and timers',`
local s=Game.new();Game.input(s,'start',true);Game.input(s,'fire',true)
for i=1,160 do Game.step(s,1/60) end
assert(#s.bullets>0 and #s.enemies>0)
Game.input(s,'restart',true)
assert(s.phase=='ready' and s.time==0 and s.hp==3000 and s.kills==0 and s.spawned==0)
assert(#s.bullets==0 and #s.enemies==0 and not s.inputs.fire)
assert(#s.damageNumbers==0 and s.hitSerial==0 and s.rng==20261113)
Game.input(s,'start',true);Game.step(s,0.1);assert(s.phase=='running')
`);
check('Malformed input, NaN and infinity are rejected without changing the world',`
local s=Game.new();Game.input(s,'start',true)
for _,dt in ipairs({-1,math.huge,-math.huge,0/0,'0.1',false}) do assert(not Game.step(s,dt)) end
assert(not Game.input(s,'teleport',true));assert(not Game.input(s,'left',123))
assert(s.time==0 and s.x==320 and s.hp==3000)
`);
check('Long stalled frames are bounded to 250ms; projectiles remain bounded',`
local s=Game.new();Game.input(s,'start',true);Game.input(s,'fire',true)
Game.step(s,100);assert(math.abs(s.time-0.25)<0.0001)
for i=1,1800 do Game.step(s,1/60);assert(#s.bullets<=32 and #s.enemies<=12 and #s.damageNumbers<=24) end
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
check('Known damage vectors: direct 360, reverse Melt 540, forward Melt 720, critical Melt 1080',`
local stats=Game.config.stats;local enemy={level=90,resistance=0.1}
assert(Combat.calculate(stats,enemy,'pyro',false,false).amount==360)
assert(Combat.calculate(stats,enemy,'cryo',true,false).amount==540)
assert(Combat.calculate(stats,enemy,'pyro',true,false).amount==720)
assert(Combat.calculate(stats,enemy,'pyro',true,true).amount==1080)
stats.mastery=1400
assert(math.abs(Combat.calculate(stats,enemy,'pyro',true,false).amount-1720.8)<0.0001)
assert(Combat.calculate(stats,enemy,'pyro',false,false).amount==360)
`);
check('Resistance handles negative, ordinary, and high-resistance branches at the boundary',`
assert(Combat.resistanceMultiplier(-0.2)==1.1)
assert(Combat.resistanceMultiplier(0)==1)
assert(math.abs(Combat.resistanceMultiplier(0.1)-0.9)<0.00001)
assert(Combat.resistanceMultiplier(0.75)==0.25)
assert(Combat.resistanceMultiplier(1)==0.2)
local stats=Game.config.stats;stats.defenseReduction=0.5
assert(math.abs(Combat.calculate(stats,{level=90,resistance=0.1},'pyro',false,false).amount-480)<0.0001)
stats.defenseReduction=1
assert(math.abs(Combat.calculate(stats,{level=90,resistance=0},'pyro',false,false).defense-10/11)<0.0001)
`);
check('Standard ICD applies at hits 1,4,7; time resets count but hits do not reset time',`
local e={};local expected={true,false,false,true,false,false,true}
for i=1,7 do local _,applied=Combat.apply(e,'pyro',0.2*(i-1));assert(applied==expected[i]) end
assert(e.icd.pyro.start==0)
local _,applied=Combat.apply(e,'pyro',2.5);assert(applied and e.icd.pyro.hits==1)
local _,blocked=Combat.apply(e,'pyro',2.6);assert(not blocked)
local other={};local _,independent=Combat.apply(other,'pyro',2.6);assert(independent)
local _,weapon=Combat.apply(e,'cryo',2.6);assert(weapon)
`);
check('Standard ICD gauge sequence ends after 24 hits until timer resets',`
local e={};local count=0
for i=1,30 do local _,applies=Combat.apply(e,'pyro',i*0.01);if applies then count=count+1 end end
assert(count==8)
local _,applies=Combat.apply(e,'pyro',3);assert(applies)
`);
check('1U aura tax, refresh, decay and both Melt consumption directions',`
local e={};Combat.apply(e,'pyro',0);assert(e.gauge==0.8)
Combat.decay(e,1);assert(e.gauge<0.8)
Combat.apply(e,'pyro',3);assert(e.gauge==0.8)
local melt=Combat.apply(e,'cryo',3);assert(melt and math.abs(e.gauge-0.3)<0.00001)
Combat.apply(e,'cryo',6);assert(e.aura==nil and e.gauge==0)
Combat.apply(e,'cryo',9);assert(e.aura=='cryo')
Combat.apply(e,'pyro',9);assert(e.aura==nil and e.gauge==0)
Combat.apply(e,'cryo',12);Combat.decay(e,9.5);assert(e.aura==nil)
`);
check('Critical RNG is replayable and damage popup data carries actual hit results',`
local a,b=Game.new(),Game.new()
for i=1,200 do assert(Combat.rollCritical(a,0.25)==Combat.rollCritical(b,0.25)) end
assert(not Combat.rollCritical(a,0));assert(Combat.rollCritical(a,1))
local s=Game.new();Game.input(s,'start',true);Game.input(s,'fire',true)
for i=1,90 do Game.step(s,1/60) end
assert(#s.damageNumbers>0)
for _,n in ipairs(s.damageNumbers) do assert(n.amount>0 and n.element=='pyro' and n.age<n.life) end
`);
test('Build embeds the exact source used by unit tests',()=>{
 const bundle=readFileSync(resolve(root,'exports/element-flight.lua'),'utf8');
 const project=JSON.parse(readFileSync(resolve(root,'assets/project.save.json'),'utf8'));
 assert.ok(bundle.includes(core));assert.equal(project.assets.scripts[0].source,bundle);
 assert.equal(project.assets.scripts[0].controlId,project.assets.server.root.children[0].id);
});

// These fixtures exercise the production projectile/tick path. They do not add
// any test-only actions or mutation hooks to the shipped Lua.
const reactionFixture = `
local function near(a,b,tolerance) assert(math.abs(a-b)<(tolerance or 0.001),tostring(a)..' != '..tostring(b)) end
local function enemy(id,x,y,aura)
 return {id=id,kind='scout',x=x or 320,y=y or 220,hp=100000,maxHP=100000,
   level=90,resistance=0.1,physicalResistance=0.1,armored=false,speed=0,
   aura=aura,gauge=aura and 0.8 or 0,radius=25,icd={}}
end
local function fixture(aura)
 local s=Game.new();Game.input(s,'start',true);s.nextSpawn=10000
 Game.config.stats.critRate=0
 local e=enemy(1,320,220,aura);s.enemies={e};return s,e
end
local function shot(s,e,element)
 s.bullets={{x=e.x,y=e.y-e.radius-1,element=element}}
 Game.step(s,1/60)
end
local function advance(s,duration)
 while duration>0.000001 do local dt=math.min(0.1,duration);Game.step(s,dt);duration=duration-dt end
end
`;
const reactionCheck=(name,body)=>check(name,reactionFixture+body);

reactionCheck('Seven selectable elements cycle once each and projectiles retain their launch element',`
local s=Game.new();Game.input(s,'start',true)
local order={'pyro','cryo','hydro','electro','anemo','geo','dendro'}
for _,element in ipairs(order) do assert(s.element==element);Game.input(s,'switch',true) end
assert(s.element=='pyro')
for _,element in ipairs(order) do
 assert(Game.input(s,'select_'..element,true));assert(s.element==element)
end
assert(not Game.input(s,'select_fake',true))
Game.input(s,'select_hydro',true);Game.input(s,'fire',true);Game.step(s,1/60)
local fired=s.bullets[1];assert(fired.element=='hydro')
Game.input(s,'select_dendro',true);assert(fired.element=='hydro')
`);
reactionCheck('Vaporize uses the correct 2x Hydro and 1.5x Pyro direction with gauge consumption',`
local s,e=fixture('pyro');shot(s,e,'hydro')
near(100000-e.hp,720);assert(s.lastReactionName=='vaporize')
assert(e.aura==nil)
local s2,e2=fixture('hydro');shot(s2,e2,'pyro')
near(100000-e2.hp,540);assert(e2.aura=='hydro' and e2.gauge>0.29)
`);
reactionCheck('Modern transformative coefficients ignore ATK, ordinary damage bonus, crit and defense',`
local stats=Game.config.stats;local target=enemy(1)
local vectors={overload=3580.9623,superconduct=1953.2522,electrocharged=2604.3363,
 swirl=781.3009,burning=325.5420,bloom=2604.3363,hyperbloom=3906.5044,burgeon=3906.5044,shatter=3906.5044}
for name,expected in pairs(vectors) do near(Combat.transformative(stats,target,'pyro',name),expected) end
local before=Combat.transformative(stats,target,'pyro','overload')
stats.attack=900000;stats.damageBonus=50;stats.critDamage=20;target.level=999
near(Combat.transformative(stats,target,'pyro','overload'),before)
stats.mastery=2000;near(Combat.transformative(stats,target,'pyro','overload'),before*9)
target.resistance=0;near(Combat.transformative(stats,target,'pyro','overload'),before*10)
`);
reactionCheck('Overload damages nearby enemies, excludes distant enemies and knocks targets back',`
local s,e=fixture('electro');local close=enemy(2,370,220);local far=enemy(3,620,220)
s.enemies={e,close,far};local y=e.y;shot(s,e,'pyro')
assert(s.lastReactionName=='overload' and s.reactions==1)
assert(e.hp<100000-360 and close.hp<100000 and far.hp==100000)
assert(e.y>y and close.y>y)
assert(#s.effects>0)
`);
reactionCheck('Freeze actually stops movement, expires, and adds no independent damage instance',`
local s,e=fixture('hydro');e.speed=60;shot(s,e,'cryo')
assert(s.lastReactionName=='freeze' and e.frozenUntil>s.time)
near(100000-e.hp,360)
local y=e.y;advance(s,0.25);near(e.y,y)
local expiry=e.frozenUntil;advance(s,expiry-s.time+0.2);assert(e.y<y)
`);
reactionCheck('Superconduct shreds physical resistance for 12 seconds without buffing elemental damage',`
local s,e=fixture('electro');shot(s,e,'cryo')
assert(s.lastReactionName=='superconduct')
near(Combat.calculate(Game.config.stats,e,'physical',false,false).amount,460)
near(Combat.calculate(Game.config.stats,e,'pyro',false,false).amount,360)
near(e.physicalShredUntil-s.time,12)
advance(s,12.1)
near(Combat.calculate(Game.config.stats,e,'physical',false,false).amount,360)
`);
reactionCheck('Electro-charged produces bounded periodic damage and affects nearby wet enemies',`
local s,e=fixture('hydro');local wet=enemy(2,370,220,'hydro');local far=enemy(3,620,220,'hydro')
s.enemies={e,wet,far};shot(s,e,'electro')
assert(s.lastReactionName=='electrocharged' and e.ecUntil>s.time)
local first=e.hp;local wetFirst=wet.hp
advance(s,1.1);assert(e.hp<first and wet.hp<wetFirst and far.hp==100000)
advance(s,10);local stopped=e.hp;advance(s,2);near(e.hp,stopped)
`);
reactionCheck('Pyro Swirl spreads real aura and damage; Hydro Swirl only spreads Wet to neighbours',`
local s,e=fixture('pyro');local close=enemy(2,370,220);local far=enemy(3,620,220)
s.enemies={e,close,far};shot(s,e,'anemo')
assert(s.lastReactionName=='swirl' and close.aura=='pyro' and close.hp<100000)
assert(far.hp==100000 and far.aura==nil)
local h,w=fixture('hydro');local other=enemy(2,370,220);h.enemies={w,other};shot(h,w,'anemo')
assert(h.lastReactionName=='swirl' and other.aura=='hydro')
near(other.hp,100000);assert(w.hp<100000-360)
`);
reactionCheck('Crystallize requires pickup, absorbs collision damage, and expires after 15 seconds',`
local s,e=fixture('pyro');e.hp=300;shot(s,e,'geo')
assert(s.lastReactionName=='crystallize' and #s.shards==1 and s.shield==0)
assert(#s.enemies==0,'Crystallize should still drop a shard on a lethal hit')
local shard=s.shards[1];s.x=shard.x;s.y=shard.y;Game.step(s,1/60)
assert(#s.shards==0 and s.shield>1000)
local shield=s.shield;local untilTime=s.shieldUntil
s.enemies={enemy(2,s.x,s.y+1)};Game.step(s,1/60)
assert(s.hp==3000);near(s.shield,shield-1000)
near(untilTime-s.time,15-1/60)
advance(s,untilTime-s.time+0.1);assert(s.shield==0)
`);
reactionCheck('Picking up a second Crystallize shield refreshes protection without stacking capacities',`
local s,e=fixture('pyro');e.hp=300;shot(s,e,'geo')
local shard=s.shards[1];s.x=shard.x;s.y=shard.y;Game.step(s,1/60)
local first=s.shield;local originalExpiry=s.shieldUntil
advance(s,0.5)
local nextEnemy=enemy(2,320,420,'cryo');nextEnemy.hp=300;s.enemies={nextEnemy};shot(s,nextEnemy,'geo')
local second=s.shards[1];s.x=second.x;s.y=second.y;Game.step(s,1/60)
near(s.shield,first);assert(s.shieldUntil>originalExpiry)
`);
reactionCheck('Burning deals periodic damage and then stops without an infinite status loop',`
local s,e=fixture('dendro');shot(s,e,'pyro')
assert(s.lastReactionName=='burning' and e.burningUntil>s.time)
local first=e.hp;advance(s,0.6);assert(e.hp<first)
advance(s,15);local stopped=e.hp;advance(s,2);near(e.hp,stopped)
`);
reactionCheck('Bloom core persists before six seconds then ruptures for actual Dendro damage',`
local s,e=fixture('dendro');e.y=500;e.speed=35;s.x=100;shot(s,e,'hydro')
assert(s.lastReactionName=='bloom' and #s.cores==1)
local direct=e.hp;advance(s,5.8);assert(#s.cores==1);near(e.hp,direct)
advance(s,0.3);assert(#s.cores==0 and e.hp<direct)
`);
reactionCheck('Reaction splash kills each enemy exactly once and cleanup cannot skip adjacent victims',`
local s,e=fixture('electro');e.hp=500
local close=enemy(2,370,220);close.hp=1000
local far=enemy(3,620,220);far.hp=1000
s.enemies={e,close,far};shot(s,e,'pyro')
assert(s.kills==2 and #s.enemies==1 and s.enemies[1].id==3)
local killed=0;for _,ev in ipairs(Game.drainEvents(s)) do if ev.kind=='kill' then killed=killed+1 end end
assert(killed==2)
advance(s,1);assert(s.kills==2)
`);
reactionCheck('A sixth Bloom core detonates the oldest and leaves at most five cores',`
local s=Game.new();Game.input(s,'start',true);s.nextSpawn=10000;Game.config.stats.critRate=0
s.enemies={};for i=1,6 do s.enemies[i]=enemy(i,80+80*(i-1),400,'dendro') end
shot(s,s.enemies[1],'hydro');local oldest=s.cores[1]
for i=2,6 do shot(s,s.enemies[i],'hydro') end
assert(#s.cores==5)
for _,core in ipairs(s.cores) do assert(core~=oldest) end
assert(s.enemies[1].hp<100000-360)
`);
reactionCheck('Hyperbloom converts a core into targeted damage and does not apply Dendro',`
local s,e=fixture('dendro');shot(s,e,'hydro');local core=s.cores[1]
e.aura=nil;e.gauge=0;local before=e.hp
s.bullets={{x=core.x,y=core.y-8,element='electro'}};Game.step(s,1/60);advance(s,0.8)
assert(#s.cores==0 and s.lastReactionName=='hyperbloom' and e.hp<before)
assert(e.aura~='dendro')
`);
reactionCheck('Burgeon consumes a core, hits nearby enemies and excludes distant targets',`
local s,e=fixture('dendro');local close=enemy(2,370,220);local far=enemy(3,620,220)
s.enemies={e,close,far};shot(s,e,'hydro');local core=s.cores[1]
e.aura=nil;e.gauge=0
s.bullets={{x=core.x,y=core.y-8,element='pyro'}};Game.step(s,1/60)
assert(#s.cores==0 and s.lastReactionName=='burgeon')
assert(close.hp<100000 and far.hp==100000 and close.aura~='dendro')
`);
reactionCheck('Quicken enables additive Aggravate and Spread; additives can crit and obey application ICD',`
local s,e=fixture('dendro');shot(s,e,'electro')
assert(s.lastReactionName=='quicken' and e.quickenUntil>s.time)
local _,applies,blocked=Combat.apply(e,'electro',s.time+0.1);assert(not applies and blocked==nil)
local _,applies2,aggravate=Combat.apply(e,'electro',s.time+3)
assert(applies2 and aggravate.name=='aggravate')
local _,applies3,spread=Combat.apply(e,'dendro',s.time+3.1)
assert(applies3 and spread.name=='spread')
local stats=Game.config.stats
local a=Combat.calculate(stats,e,'electro',aggravate,false).amount
local d=Combat.calculate(stats,e,'dendro',spread,false).amount
near(a,(800+1446.8535*1.15)*0.5*0.9)
near(d,(800+1446.8535*1.25)*0.5*0.9)
near(Combat.calculate(stats,e,'electro',aggravate,true).amount,a*1.5)
`);
reactionCheck('Unsupported element pairs do not invent damage reactions or attach Anemo/Geo auras',`
for _,pair in ipairs({{'cryo','dendro'},{'dendro','cryo'},{'dendro','anemo'},{'dendro','geo'}}) do
 local s,e=fixture(pair[1]);shot(s,e,pair[2]);assert(s.reactions==0)
end
for _,element in ipairs({'anemo','geo'}) do
 local s,e=fixture(nil);shot(s,e,element);assert(e.aura==nil and s.reactions==0)
end
`);
reactionCheck('Pause freezes all reaction timers and restart clears shields, cores, statuses and effects',`
local s,e=fixture('dendro');shot(s,e,'hydro');assert(#s.cores==1)
local time=s.time;local age=s.cores[1].age
Game.input(s,'pause',true);advance(s,10)
assert(s.time==time and #s.cores==1 and s.cores[1].age==age)
Game.input(s,'pause',true);advance(s,0.2);assert(s.cores[1].age>age)
Game.input(s,'restart',true)
assert(s.phase=='ready' and #s.cores==0 and #s.shards==0 and #s.effects==0 and s.shield==0)
assert(#s.enemies==0 and #s.damageNumbers==0 and s.reactions==0)
`);
reactionCheck('Blunt Geo shatters Frozen targets and actually benefits from Superconduct physical shred',`
local function run(withShred)
 local s,e=fixture(withShred and 'electro' or 'hydro')
 if withShred then
  shot(s,e,'cryo');assert(s.lastReactionName=='superconduct')
  advance(s,3);shot(s,e,'hydro')
 end
 shot(s,e,'cryo');assert(e.frozenUntil>s.time)
 shot(s,e,'geo');assert(s.lastReactionName=='shatter')
 assert((e.frozenUntil or 0)<=s.time)
 for i=#s.damageNumbers,1,-1 do
  local n=s.damageNumbers[i]
  if n.reaction=='shatter' then assert(n.element=='physical' and not n.critical);return n.amount end
 end
 error('Shatter must produce an actual physical damage instance')
end
near(run(false),3906.50445)
near(run(true),4991.644575)
`);
reactionCheck('Rapid reactions keep effect, popup and uncollected shard pools bounded',`
local s=Game.new();Game.input(s,'start',true);s.nextSpawn=10000;Game.config.stats.critRate=0
for i=1,30 do
 local e=enemy(i,320,500,'electro');s.enemies={e};shot(s,e,'pyro')
 assert(#s.effects<=24 and #s.damageNumbers<=24)
end
assert(s.reactions==30 and #s.effects==24)
for i=1,12 do
 local e=enemy(i+100,320,500,'pyro');e.hp=300;s.enemies={e};shot(s,e,'geo')
 assert(#s.shards<=8 and #s.effects<=24 and #s.damageNumbers<=24)
end
assert(#s.shards==8)
`);
reactionCheck('Lethal core self-damage freezes the remaining same-frame reactions and later steps',`
local s,e=fixture(nil);s.hp=1;s.x=320;s.y=100;e.x=320;e.y=160
s.cores={{id=1,x=320,y=130,age=5.999,life=6,element='dendro'},
 {id=2,x=320,y=130,age=5.999,life=6,element='dendro'}}
Game.step(s,1/60)
assert(s.phase=='defeat' and s.hp==0)
near(100000-e.hp,2604.3363)
assert(#s.cores==1 and s.reactions==1)
local hp,time,serial=e.hp,s.time,s.hitSerial
Game.step(s,0.25)
assert(e.hp==hp and s.time==time and s.hitSerial==serial and #s.cores==1)
`);
reactionCheck('Pyro and Electro spread by Swirl convert nearby Bloom cores into their actual follow-up reactions',`
for _,element in ipairs({'pyro','electro'}) do
 local s,e=fixture('dendro');shot(s,e,'hydro');assert(#s.cores==1)
 local source=enemy(2,370,220,element);s.enemies={e,source}
 local before=e.hp;shot(s,source,'anemo');advance(s,0.5)
 local expected=element=='pyro' and 'burgeon' or 'hyperbloom'
 assert(s.reactionCounts.swirl==1 and s.reactionCounts[expected]==1)
 assert(#s.cores==0 and e.hp<before)
end
`);
