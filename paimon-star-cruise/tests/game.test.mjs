import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import fengari from 'fengari';

const { lua, lauxlib, lualib, to_luastring, to_jsstring } = fengari;
const read = name => readFileSync(fileURLToPath(new URL(name, import.meta.url)), 'utf8');
const source = read('../src/combat.lua') + '\n' + read('../src/game-core.lua');
const fixture = `
local function equal(actual, expected)
    assert(actual == expected, tostring(actual).." differs from "..tostring(expected))
end
local function approx(actual, expected, eps)
    assert(math.abs(actual-expected) < (eps or 0.0001), tostring(actual).." differs from "..tostring(expected))
end
local function arena()
    local s=Game.new()
    Game.input(s,"start"); s.spawned=11;s.spawnTimer=10000;s.stats.critRate=0
    return s
end
local function enemy(s,x,y,hp)
    local e={id=#s.enemies+1,x=x or 320,y=y or 300,hp=hp or 50000,maxHP=hp or 50000,
        level=90,res=0.1,speed=0,kind="scout"}
    s.enemies[#s.enemies+1]=e;return e
end
local function hit(s,e,...)
    for _,element in ipairs({...}) do Game.hit(s,e,element) end
end
local function coreShot(s,x,y,element)
    s.bullets[#s.bullets+1]={x=x,y=y-14,element=element};Game.step(s,1/60)
end
`;
function check(name, code) {
  test(name, () => {
    const L = lauxlib.luaL_newstate();
    try {
      lualib.luaL_openlibs(L);
      const result = lauxlib.luaL_dostring(L, to_luastring(source+'\n'+fixture+'\n'+code));
      assert.equal(result, lua.LUA_OK, result === lua.LUA_OK ? undefined : to_jsstring(lua.lua_tostring(L,-1)));
    } finally {
      lua.lua_close(L);
    }
  });
}
check('seven elements cycle; fired projectiles retain launch element', `
local s=Game.new();Game.input(s,"start")
for i,name in ipairs(Combat.elements) do equal(s.element,name);Game.input(s,"switch") end
equal(s.element,"pyro");Game.input(s,"fire");Game.step(s,1/60);Game.input(s,"select_hydro")
equal(s.bullets[1].element,"pyro");equal(s.element,"hydro")`);
check('ordinary damage and crit use ATK, talent, defense and resistance', `
local s=arena();local e=enemy(s)
approx(Combat.direct(s.stats,e,"cryo",nil,false,0),360)
approx(Combat.direct(s.stats,e,"cryo",nil,true,0),540)
e.res=0.8;approx(Combat.resistance(e,"pyro",0),1/4.2)
e.res=-0.4;approx(Combat.resistance(e,"pyro",0),1.2)`);
check('standard application ICD allows first, fourth and timed-reset hits, per target and element', `
local s=arena();local a=enemy(s);local b=enemy(s)
for i=1,7 do equal(Combat.canApply(a,"pyro",i*0.01),((i-1)%3)==0) end
equal(Combat.canApply(b,"pyro",0.1),true);equal(Combat.canApply(a,"hydro",0.1),true)
equal(Combat.canApply(a,"pyro",2.51),true)`);
check('both directions of Melt and Vaporize use asymmetric multipliers and consume aura units', `
local s=arena()
for _,t in ipairs({{"pyro","cryo","melt",1.5},{"cryo","pyro","melt",2},
    {"pyro","hydro","vaporize",2},{"hydro","pyro","vaporize",1.5}}) do
    local e=enemy(s);Combat.apply(e,t[1],0);local r=Combat.apply(e,t[2],0.01)
    equal(r.name,t[3]);equal(r.amp,t[4]);approx(e.gauge,r.amp==2 and 0 or 0.3)
    approx(Combat.direct(s.stats,e,t[2],r,false,0.01),360*t[4])
end`);
check('all transformative coefficients use level base, elemental mastery and target resistance', `
local s=arena();local e=enemy(s)
local coefficients={overload=2.75,superconduct=1.5,electrocharged=2,swirl=0.6,burning=0.25,
    rupture=2,hyperbloom=3,burgeon=3,shatter=3}
for k,v in pairs(coefficients) do approx(Combat.transform(s.stats,e,k,"pyro",0),1446.8535*v*0.9) end
s.stats.atk=100000;s.stats.bonus=100;s.stats.critDMG=100;e.level=200;s.stats.em=100
approx(Combat.transform(s.stats,e,"overload","pyro",0),1446.8535*2.75*0.9*(1+1600/2100))
s.stats.level=89;assert(not pcall(Combat.transform,s.stats,e,"overload","pyro",0))`);
check('Overload damages nearby enemies, knocks back and excludes distant enemies', `
local s=arena();local a=enemy(s);local b=enemy(s,390);local c=enemy(s,600);local behind=enemy(s,320,200)
hit(s,a,"pyro","electro");equal(s.lastReactionName,"overload")
approx(b.maxHP-b.hp,3580.9624125);equal(b.y,336);equal(c.hp,c.maxHP);assert(behind.hp<behind.maxHP)`);
check('Freeze stops motion and has no independent damage; it expires or shatters', `
local s=arena();local a=enemy(s);a.speed=60
hit(s,a,"hydro","cryo");equal(s.lastReactionName,"freeze");approx(a.hp,a.maxHP-720)
Game.step(s,1);equal(a.y,300);Game.step(s,1.2);assert(a.y<300)
local b=enemy(s);hit(s,b,"hydro","cryo","geo");equal(s.lastReactionName,"shatter");equal(b.frozenUntil,0)`);
check('Superconduct reduces only physical resistance for twelve seconds and boosts Shatter', `
local s=arena();local e=enemy(s)
hit(s,e,"cryo","electro");equal(s.lastReactionName,"superconduct")
approx(Combat.resistance(e,"physical",11.99),1.15);approx(Combat.resistance(e,"cryo",11.99),0.9)
approx(Combat.resistance(e,"physical",12),0.9)
approx(Combat.transform(s.stats,e,"shatter","physical",10),4991.644575)`);
check('Electro-Charged pulses twice and arcs only to nearby wet enemies', `
local s=arena();local e=enemy(s);local wet=enemy(s,400);local dry=enemy(s,420);local far=enemy(s,600)
Combat.setAura(wet,"hydro");Combat.setAura(far,"hydro");hit(s,e,"hydro","electro")
local per=Combat.transform(s.stats,wet,"electrocharged","electro",0)
approx(wet.maxHP-wet.hp,per);Game.step(s,2.2);approx(wet.maxHP-wet.hp,2*per)
equal(dry.hp,dry.maxHP);equal(far.hp,far.maxHP)`);
check('Pyro Swirl spreads damage and aura, Hydro Swirl only spreads Wet to neighbors', `
for _,elem in ipairs({"pyro","hydro"}) do
    local s=arena();local a=enemy(s);local b=enemy(s,410);local far=enemy(s,600)
    hit(s,a,elem,"anemo");equal(s.lastReactionName,"swirl");equal(b.aura,elem);equal(far.aura,nil)
    if elem=="pyro" then assert(b.hp<b.maxHP) else equal(b.hp,b.maxHP) end
end`);
check('Crystallize requires shard pickup; shields refresh and transfer excess collision damage', `
local s=arena();local e=enemy(s);hit(s,e,"pyro","geo");equal(#s.shards,1);equal(s.shield,0)
s.shards[1].x=s.x;s.shards[1].y=s.y;Game.step(s,1/60);approx(s.shield,1851.0603)
s.shards[1]={x=s.x,y=s.y,element="hydro",life=15};Game.step(s,1/60);approx(s.shield,1851.0603)
equal(s.shieldElement,"hydro");s.shield=400;enemy(s,s.x,s.y,1000);Game.step(s,1/60);approx(s.hp,2400)
s.shards[1]={x=s.x,y=s.y,element="cryo",life=15};Game.step(s,1/60);Game.step(s,15.1);equal(s.shield,0)`);
check('Burning ticks in a bounded area for two seconds', `
local s=arena();local e=enemy(s);local near=enemy(s,350);local far=enemy(s,410)
hit(s,e,"dendro","pyro");Game.step(s,2.1)
approx(near.maxHP-near.hp,8*Combat.transform(s.stats,near,"burning","pyro",0));equal(far.hp,far.maxHP)
local hp=near.hp;Game.step(s,1);equal(near.hp,hp)`);
check('Bloom cores expire after six seconds and a sixth core explodes the oldest', `
local s=arena();local e=enemy(s);local target=enemy(s,320,90);s.x=30
hit(s,e,"hydro","dendro");equal(s.lastReactionName,"bloom");equal(#s.cores,1)
Game.step(s,5.8);equal(#s.cores,1);equal(target.hp,target.maxHP)
Game.step(s,0.3);equal(#s.cores,0);assert(target.hp<target.maxHP)
local p=arena();for i=1,6 do local q=enemy(p,100+10*i);hit(p,q,"hydro","dendro") end
equal(#p.cores,5);equal(p.cores[1].x,120);assert(p.enemies[1].hp<p.enemies[1].maxHP-720)`);
check('Hyperbloom creates a moving seeker and deals Dendro damage without applying Dendro', `
local s=arena();local target=enemy(s,430,330)
s.cores[1]={x=320,y=250,life=6};coreShot(s,320,250,"electro")
equal(s.lastReactionName,"hyperbloom");equal(#s.cores,0);assert(s.bullets[1].seeker)
equal(target.hp,target.maxHP);Game.step(s,0.3)
approx(target.maxHP-target.hp,Combat.transform(s.stats,target,"hyperbloom","dendro",0));equal(target.aura,nil)`);
check('Burgeon consumes the core, hits nearby enemies, and excludes distant ones', `
local s=arena();local a=enemy(s);local b=enemy(s,400);local c=enemy(s,600)
s.cores[1]={x=320,y=300,life=6};coreShot(s,320,300,"pyro")
equal(s.lastReactionName,"burgeon");equal(#s.cores,0);assert(a.hp<a.maxHP and b.hp<b.maxHP);equal(c.hp,c.maxHP)`);
check('Swirled Pyro and Electro trigger Bloom cores', `
for _,element in ipairs({"pyro","electro"}) do
 local s=arena();local e=enemy(s);s.cores[1]={x=e.x+90,y=e.y,life=6};hit(s,e,element,"anemo")
 equal(#s.cores,0);equal(s.lastReactionName,element=="pyro" and "burgeon" or "hyperbloom")
end`);
check('Quicken enables additive Aggravate and Spread with crit and application ICD', `
local s=arena()
for _,element in ipairs({"electro","dendro"}) do
 local a=enemy(s);Combat.apply(a,"dendro",0);equal(Combat.apply(a,"electro",0).name,"quicken")
 equal(Combat.apply(a,element,0.2),nil)
 local r=Combat.apply(a,element,2.6);equal(r.name,element=="electro" and "aggravate" or "spread")
 local raw=(800+1446.8535*(element=="electro" and 1.15 or 1.25))*0.5*0.9
 approx(Combat.direct(s.stats,a,element,r,true,2.6),1.5*raw)
end`);
check('unsupported combinations retain existing aura; Geo and Anemo cannot supply one', `
local e={};equal(Combat.apply(e,"geo",0),nil);equal(e.aura,nil)
equal(Combat.apply(e,"anemo",0),nil);equal(e.aura,nil)
Combat.apply(e,"dendro",0);equal(Combat.apply(e,"cryo",0),nil);equal(e.aura,"dendro")
Combat.decay(e,10);equal(e.aura,nil)`);
check('pool limits, one kill per enemy, pause and restart', `
local s=arena();local q=enemy(s);for i=1,30 do q.icd={};Combat.setAura(q,"hydro");Game.hit(s,q,"geo") end
equal(#s.shards,8);equal(#s.damageNumbers,24);equal(#s.effects,24)
local a=enemy(s,330,300,100);local b=enemy(s,340,300,100);Combat.setAura(q,nil);hit(s,q,"pyro","electro")
local n=s.kills;assert(n>=2);Game.step(s,0.1);equal(s.kills,n)
s.cores[1]={x=50,y=260,life=6};Game.input(s,"pause");local t=s.time
Game.step(s,8);equal(s.cores[1].life,6);equal(s.time,t)
Game.input(s,"restart");equal(s.phase,"ready");equal(#s.cores,0);equal(#s.shards,0);equal(s.kills,0)`);
check('lethal Bloom self-damage terminates frame and stops later damage', `
local s=arena();s.hp=1
local target=enemy(s,570,530)
s.cores[1]={x=570,y=530,life=0};s.cores[2]={x=s.x,y=s.y,life=0}
Game.step(s,1/60);equal(s.phase,"defeat");equal(target.hp,target.maxHP)
local t=s.time;Game.step(s,2);equal(s.time,t)`);
check('no-shot defeat and input-only full victory with all twelve kills', `
local s=Game.new();Game.input(s,"primary");Game.step(s,45);equal(s.phase,"defeat")
Game.input(s,"restart");Game.input(s,"start");Game.input(s,"fire")
for tick=1,3600 do
 if s.phase~="running" then break end
 local e=s.enemies[1]
 Game.input(s,"right",e~=nil and e.x>s.x+3);Game.input(s,"left",e~=nil and e.x<s.x-3)
 if tick%14==1 then
  Game.input(s,tick%28==1 and "select_pyro" or "select_cryo")
 end
 Game.step(s,1/60)
end
equal(s.phase,"victory");equal(s.kills,12);assert(s.reactions>=1)`);
