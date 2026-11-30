-- Generated; edit src/combat.lua, src/game-core.lua and src/client-ui.lua.
-- Genshin formula subset; radius/time adaptations live in game-core.lua.
-- Complex multi-aura priority is scoped, not a native engine clone.
local Combat = {}
Combat.elements={'pyro','cryo','hydro','electro','anemo','geo','dendro'}
Combat.multipliers={overload=2.75,superconduct=1.5,electrocharged=2,swirl=0.6,
  burning=0.25,bloom=2,hyperbloom=3,burgeon=3,shatter=3}
function Combat.resistanceMultiplier(resistance)
  if resistance < 0 then return 1-resistance/2 end
  if resistance < 0.75 then return 1-resistance end
  return 1/(4*resistance+1)
end
function Combat.levelMultiplier(stats)
  assert(stats.level==90 or stats.levelMultiplier~=nil,'Reaction level table only verified at level 90')
  return stats.levelMultiplier or 1446.8535
end
function Combat.resistance(target,element)
  local r=target.resistances and target.resistances[element] or target.resistance or 0.1
  if element=='physical' and (target.physicalShredUntil or 0)>(target.combatTime or 0) then r=r-0.4 end
  return r
end
function Combat.calculate(stats,target,element,reaction,critical)
  local name=type(reaction)=='table' and reaction.name or (reaction==true and 'melt' or reaction)
  local def=(stats.level+100)/((stats.level+100)+(target.level+100)*
    (1-math.min(0.9,stats.defenseReduction or 0))*(1-(stats.defenseIgnore or 0)))
  local res=Combat.resistanceMultiplier(Combat.resistance(target,element)-(stats.resistanceReduction or 0))
  local amplify=1;local em=stats.mastery or 0
  if name=='melt' or name=='vaporize' then
    local forward=(name=='melt' and element=='pyro') or (name=='vaporize' and element=='hydro')
    amplify=(forward and 2 or 1.5)*(1+2.78*em/(em+1400)+(stats.reactionBonus or 0))
  end
  local additive=0
  if name=='aggravate' or name=='spread' then
    additive=(name=='aggravate' and 1.15 or 1.25)*Combat.levelMultiplier(stats)*
      (1+5*em/(1200+em)+(stats.reactionBonus or 0))
  end
  local base=stats.attack*stats.talentMultiplier
  local amount=(base+additive)*(1+stats.damageBonus)*(critical and (1+stats.critDamage) or 1)*def*res*amplify
  return {amount=amount,base=base,additive=additive,defense=def,resistance=res,amplify=amplify,critical=critical}
end
function Combat.transformative(stats,target,element,name)
  local em=stats.mastery or 0
  return (Combat.multipliers[name] or 0)*Combat.levelMultiplier(stats)*
    (1+16*em/(2000+em)+(stats.reactionBonus or 0))*
    Combat.resistanceMultiplier(Combat.resistance(target,element)-(stats.resistanceReduction or 0))
end
function Combat.shieldStrength(stats)
  assert(stats.level==90 or stats.shieldBase~=nil,'Shield level table only verified at level 90')
  local em=stats.mastery or 0
  return (stats.shieldBase or 1851.0603)*(1+(40/9)*em/(1400+em))
end
function Combat.decay(target,dt,now)
  target.combatTime=now or ((target.combatTime or 0)+dt)
  if target.aura then
    target.gauge=math.max(0,(target.gauge or 0)-dt/11.875)
    if target.gauge<=0.0000001 then target.aura=nil;target.gauge=0 end
  end
  if (target.physicalShredUntil or 0)<=target.combatTime then target.physicalShred=0 end
end
local function consume(target,units)
  target.gauge=math.max(0,(target.gauge or 0)-units)
  if target.gauge<=0.0000001 then target.aura=nil;target.gauge=0 end
end
local function attach(target,element)
  if element~='anemo' and element~='geo' then target.aura=element;target.gauge=0.8 end
end
local function pair(a,b,x,y) return (a==x and b==y) or (a==y and b==x) end
-- First two return values preserve the M1 melt/apply API. Third is reaction metadata.
function Combat.apply(target,element,now,spreadApplication)
  target.combatTime=now;target.icd=target.icd or {}
  local group=target.icd[element];local applies=spreadApplication==true
  if not spreadApplication then
    if group==nil or now-group.start>=2.5-0.0000001 then
      group={start=now,hits=1};target.icd[element]=group;applies=true
    else group.hits=group.hits+1;applies=group.hits<=24 and (group.hits-1)%3==0 end
  end
  -- This level's Geo projectiles are blunt; shatter isn't gated by aura ICD.
  if element=='geo' and (target.frozenUntil or 0)>now then
    target.frozenUntil=0;target.aura=nil;target.gauge=0
    return false,applies,{name='shatter',element='physical'}
  end
  if not applies then return false,false,nil end
  if (target.quickenUntil or 0)>now and (element=='hydro' or element=='pyro') then
    attach(target,'dendro');target.quickenUntil=0
  end
  if (target.quickenUntil or 0)>now and (element=='electro' or element=='dendro') then
    attach(target,element)
    return false,true,{name=element=='electro' and 'aggravate' or 'spread',element=element}
  end
  local aura=target.aura
  if aura==nil then attach(target,element);return false,true,nil end
  if aura==element then attach(target,element);return false,true,nil end
  local r={aura=aura,element=element}
  if pair(aura,element,'pyro','cryo') then
    r.name='melt';consume(target,element=='pyro' and 2 or 0.5);target.frozenUntil=0
  elseif pair(aura,element,'pyro','hydro') then
    r.name='vaporize';consume(target,element=='hydro' and 2 or 0.5);target.burningUntil=0
  elseif pair(aura,element,'pyro','electro') then
    r.name='overload';r.element='pyro';consume(target,1)
  elseif pair(aura,element,'cryo','electro') then
    r.name='superconduct';r.element='cryo';consume(target,1)
  elseif pair(aura,element,'cryo','hydro') then
    r.name='freeze';r.element='cryo';attach(target,'cryo')
  elseif pair(aura,element,'hydro','electro') then
    r.name='electrocharged';r.element='electro'
    target.ecHydro=0.8;target.ecElectro=0.8;attach(target,'hydro')
  elseif (element=='anemo' or element=='geo') and
    (aura=='pyro' or aura=='hydro' or aura=='cryo' or aura=='electro') then
    r.name=element=='anemo' and 'swirl' or 'crystallize';r.element=aura
    if element=='geo' and (target.lastCrystal or -100)+1>now then return false,true,nil end
    if element=='geo' then target.lastCrystal=now end
    consume(target,0.5)
  elseif pair(aura,element,'pyro','dendro') then
    r.name='burning';r.element='pyro';attach(target,'pyro');target.quickenUntil=0
  elseif pair(aura,element,'hydro','dendro') then
    r.name='bloom';r.element='dendro';consume(target,element=='hydro' and 0.5 or 2);target.quickenUntil=0
  elseif pair(aura,element,'electro','dendro') then
    r.name='quicken';r.element='dendro';attach(target,'dendro')
  else
    -- Neutral coexistence preserves the first displayed aura in this preview.
    return false,true,nil
  end
  return r.name=='melt',true,r
end
function Combat.rollCritical(state,rate)
  state.rng=(state.rng*16807.0)%2147483647
  return (state.rng-1)/2147483646<rate
end

-- Deterministic seven-element Paimon flight. Distances are local arena units.
local Game = {}
local C={width=640,height=600,speed=300,bulletSpeed=620,fireInterval=0.22,
 total=12,spawnInterval=1.8,maxBullets=32,playerRadius=15,maxHP=3000,
 collisionDamage=1000,maxDamageNumbers=24,maxEffects=24,maxCores=5,maxShards=8,
 stats={level=90,attack=1000,talentMultiplier=0.8,damageBonus=0,critRate=0.25,critDamage=0.5,mastery=0}}
Game.config=C
local function clamp(x,lo,hi) return math.max(lo,math.min(hi,x)) end
local function finite(x) return type(x)=='number' and x==x and x~=math.huge and x~=-math.huge end
local function event(s,kind,detail) s.events[#s.events+1]={kind=kind,detail=detail or ''} end
function Game.new()
 return {phase='ready',x=320,y=65,hp=C.maxHP,kills=0,missed=0,spawned=0,
 element='pyro',reactions=0,time=0,nextSpawn=0.4,cooldown=0,
 bullets={},enemies={},inputs={left=false,right=false,up=false,down=false,fire=false},
 events={},lastReaction=0,lastReactionName='',lastReactionElement='pyro',damageFlash=0,damageNumbers={},hitSerial=0,
 rng=20261113,effects={},cores={},shards={},shield=0,shieldUntil=0,shieldElement=nil,
 coreSerial=0,reactionCounts={},pendingSeekers={}}
end
function Game.input(s,action,down)
 if type(s)~='table' or type(action)~='string' then return false end
 if action=='start' and down==true then
  if s.phase=='ready' then s.phase='running';event(s,'start');return true end
  return false
 end
 if action=='restart' and down==true then
  local fresh=Game.new();for k in pairs(s) do s[k]=nil end
  for k,v in pairs(fresh) do s[k]=v end;event(s,'restart');return true
 end
 if action=='pause' and down==true then
  if s.phase=='running' then s.phase='paused';event(s,'pause');return true end
  if s.phase=='paused' then s.phase='running';event(s,'resume');return true end
  return false
 end
 if down==true and (s.phase=='running' or s.phase=='ready') then
  for i,element in ipairs(Combat.elements) do
   if action=='select_'..element then s.element=element;event(s,'element',element);return true end
   if action=='switch' and s.phase=='running' and s.element==element then
    s.element=Combat.elements[i%#Combat.elements+1];event(s,'element',s.element);return true
   end
  end
 end
 if s.inputs[action]~=nil and type(down)=='boolean' then s.inputs[action]=down;return true end
 return false
end
local function effect(s,kind,x,y,element,radius)
 if #s.effects>=C.maxEffects then table.remove(s.effects,1) end
 s.effects[#s.effects+1]={kind=kind,x=x,y=y,element=element or 'anemo',age=0,life=0.8,radius=radius or 60}
end
local function number(s,e,amount,element,reaction,critical,applied)
 s.hitSerial=s.hitSerial+1
 if #s.damageNumbers>=C.maxDamageNumbers then table.remove(s.damageNumbers,1) end
 s.damageNumbers[#s.damageNumbers+1]={id=s.hitSerial,x=e.x,y=e.y,amount=amount,
  targetKey=(e.kind or 'core')..':'..tostring(e.id or ''),
  element=element,age=0,life=0.95,reaction=reaction,melt=reaction=='melt',critical=critical or false,applied=applied}
end
local function reaction(s,name,e,element)
 if s.phase~='running' then return end
 s.reactions=s.reactions+1;s.lastReaction=0.9;s.lastReactionName=name;s.lastReactionElement=element
 s.reactionCounts[name]=(s.reactionCounts[name] or 0)+1
 event(s,'reaction',name)
 if name=='melt' then event(s,'melt',tostring(e.id or '')) end
 effect(s,name,e.x,e.y,element)
 if name~='melt' and name~='vaporize' and name~='aggravate' and name~='spread' then
  number(s,e,0,element,name,false,true)
 end
end
local function damage(s,reason,amount,element)
 if s.phase~='running' then return end
 amount=amount or C.collisionDamage;element=element or 'physical'
 if s.shield>0 and s.shieldUntil>s.time then
  local efficiency=s.shieldElement==element and 2.5 or 1
  local absorbed=math.min(amount,s.shield*efficiency)
  s.shield=math.max(0,s.shield-absorbed/efficiency);amount=amount-absorbed
  event(s,'shield_absorb',tostring(math.floor(absorbed+0.5)))
 end
 s.hp=math.max(0,s.hp-amount);s.damageFlash=0.25;event(s,'damage',reason)
 if s.hp==0 and s.phase=='running' then s.phase='defeat';event(s,'defeat') end
end
local function deal(s,e,amount,element,name,critical,applied)
 if s.phase~='running' or e.hp<=0 then return false end
 e.hp=e.hp-amount;number(s,e,amount,element,name,critical,applied)
 event(s,'hit',element..':'..tostring(math.floor(amount+0.5))..':'..
  (critical and 'critical' or 'normal')..':'..(name or 'direct'))
 if e.hp<=0 then s.kills=s.kills+1;event(s,'kill',e.kind..':'..tostring(e.id));return true end
 return false
end
local function allowedDamage(e,name,now)
 e.reactionDamageICD=e.reactionDamageICD or {}
 local key=(name=='bloom' or name=='hyperbloom' or name=='burgeon') and 'cores' or name
 local maxHits=(name=='overload' or name=='electrocharged') and 1 or 2
 if name=='burning' then return true end
 local window=e.reactionDamageICD[key]
 if window==nil or now-window.time>=0.5-0.0000001 then
  e.reactionDamageICD[key]={time=now,hits=1};return true
 end
 if window.hits>=maxHits then return false end
 window.hits=window.hits+1;return true
end
local function area(s,x,y,radius,name,element)
 if s.phase~='running' then return end
 effect(s,name,x,y,element,radius)
 for _,other in ipairs(s.enemies) do
  if other.hp>0 and (other.x-x)^2+(other.y-y)^2<=radius*radius then
   other.combatTime=s.time
   if name=='superconduct' then other.physicalShredUntil=s.time+12;other.physicalShred=0.4 end
   if name=='overload' then other.y=math.min(580,other.y+36) end
   if allowedDamage(other,name,s.time) then
    deal(s,other,Combat.transformative(C.stats,other,element,name),element,name,false,true)
   end
  end
 end
 if (name=='bloom' or name=='burgeon' or name=='hyperbloom') and (s.x-x)^2+(s.y-y)^2<=radius*radius then
  damage(s,name,Combat.transformative(C.stats,{level=90,resistance=0.1},'dendro',name)*0.05,'dendro')
 end
end
local function nearest(s,x,y)
 local result=nil;local distance=math.huge
 for _,e in ipairs(s.enemies) do
  local d=(e.x-x)^2+(e.y-y)^2
  if e.hp>0 and d<distance then result=e;distance=d end
 end
 return result
end
local function coreBurst(s,core,name)
 if s.phase~='running' then return end
 reaction(s,name,core,'dendro')
 if name=='hyperbloom' then
  local target=nearest(s,core.x,core.y)
  if target then
   s.pendingSeekers[#s.pendingSeekers+1]={x=core.x,y=core.y,element='dendro',homing=true,targetId=target.id,age=0}
  end
 else area(s,core.x,core.y,100,name,'dendro') end
end
local resolveReaction
resolveReaction=function(s,e,r)
 if not r or s.phase~='running' then return end
 local name=r.name;reaction(s,name,e,r.element)
 if name=='overload' then area(s,e.x,e.y,110,name,'pyro')
 elseif name=='superconduct' then area(s,e.x,e.y,100,name,'cryo')
 elseif name=='freeze' then e.frozenUntil=s.time+2
 elseif name=='shatter' then
  if allowedDamage(e,name,s.time) then deal(s,e,Combat.transformative(C.stats,e,'physical',name),'physical',name,false,true) end
 elseif name=='electrocharged' then
  e.ecUntil=s.time+2;e.nextEC=s.time+1
  e.ecHydro=math.max(0,(e.ecHydro or 0.8)-0.4);e.ecElectro=math.max(0,(e.ecElectro or 0.8)-0.4)
  if allowedDamage(e,name,s.time) then deal(s,e,Combat.transformative(C.stats,e,'electro',name),'electro',name,false,true) end
  -- Chain only to other wet enemies; chain hits don't create recursive timers.
  for _,other in ipairs(s.enemies) do
   if other~=e and other.hp>0 and other.aura=='hydro' and (other.x-e.x)^2+(other.y-e.y)^2<=150*150 and allowedDamage(other,name,s.time) then
    deal(s,other,Combat.transformative(C.stats,other,'electro',name),'electro',name,false,true)
   end
  end
 elseif name=='burning' then
  e.burningUntil=s.time+2;e.nextBurn=s.time+0.25
  area(s,e.x,e.y,45,'burning','pyro')
 elseif name=='quicken' then e.quickenUntil=s.time+8
 elseif name=='bloom' then
  if #s.cores>=C.maxCores then coreBurst(s,table.remove(s.cores,1),'bloom') end
  if s.phase~='running' then return end
  s.coreSerial=s.coreSerial+1
  s.cores[#s.cores+1]={id=s.coreSerial,x=e.x,y=e.y-12,age=0,life=6,element='dendro'}
 elseif name=='crystallize' then
  if #s.shards>=C.maxShards then table.remove(s.shards,1) end
  s.shards[#s.shards+1]={x=e.x,y=e.y,age=0,life=15,element=r.element,strength=Combat.shieldStrength(C.stats)}
 elseif name=='swirl' then
  for _,other in ipairs(s.enemies) do
   if other.hp>0 and (other.x-e.x)^2+(other.y-e.y)^2<=150*150 then
    local secondary=nil
    if other~=e then local _,_,spread=Combat.apply(other,r.element,s.time,true);secondary=spread end
    if r.element~='hydro' or other==e then
     if allowedDamage(other,'swirl',s.time) then
      local amount=Combat.transformative(C.stats,other,r.element,'swirl')
      if secondary and (secondary.name=='melt' or secondary.name=='vaporize') then
       amount=amount*Combat.calculate(C.stats,other,r.element,secondary,false).amplify
      end
      deal(s,other,amount,r.element,'swirl',false,true)
     end
    end
    if secondary then resolveReaction(s,other,secondary) end
    if s.phase~='running' then return end
   end
  end
  if r.element=='pyro' or r.element=='electro' then
   for i=#s.cores,1,-1 do
    local core=s.cores[i]
    if (core.x-e.x)^2+(core.y-e.y)^2<=150*150 then
     table.remove(s.cores,i);coreBurst(s,core,r.element=='pyro' and 'burgeon' or 'hyperbloom')
     if s.phase~='running' then return end
    end
   end
  end
 end
end
local function hit(s,e,element)
 if s.phase~='running' then return end
 local _,applied,r=Combat.apply(e,element,s.time)
 local critical=Combat.rollCritical(s,C.stats.critRate)
 local result=Combat.calculate(C.stats,e,element,r,critical)
 deal(s,e,result.amount,element,r and r.name or nil,critical,applied)
 resolveReaction(s,e,r)
end
local function tick(s,dt)
 s.time=s.time+dt;s.lastReaction=math.max(0,s.lastReaction-dt);s.damageFlash=math.max(0,s.damageFlash-dt)
 if s.shieldUntil<=s.time then s.shield=0;s.shieldElement=nil end
 for _,list in ipairs({s.damageNumbers,s.effects}) do
  for i=#list,1,-1 do local n=list[i];n.age=n.age+dt;if n.age>=n.life then table.remove(list,i) end end
 end
 local ix=(s.inputs.right and 1 or 0)-(s.inputs.left and 1 or 0)
 local iy=(s.inputs.up and 1 or 0)-(s.inputs.down and 1 or 0)
 local norm=math.sqrt(ix*ix+iy*iy);if norm>0 then ix=ix/norm;iy=iy/norm end
 s.x=clamp(s.x+ix*C.speed*dt,20,C.width-20);s.y=clamp(s.y+iy*C.speed*dt,25,C.height-25)
 if s.spawned<C.total and s.time>=s.nextSpawn then
  s.spawned=s.spawned+1
  local lanes={320,160,480,320,480,160,320,160,480,320,480,160}
  local armored=s.spawned%2==0
  s.enemies[#s.enemies+1]={id=s.spawned,kind=armored and 'armored' or 'scout',x=lanes[s.spawned],y=550,
   hp=armored and 2000 or 1000,maxHP=armored and 2000 or 1000,armored=armored,level=90,resistance=armored and 0.3 or 0.1,
   speed=armored and 58 or 78,aura=nil,gauge=0,icd={},radius=armored and 25 or 20}
  s.nextSpawn=s.nextSpawn+C.spawnInterval;event(s,'spawn',tostring(s.spawned))
 end
 s.cooldown=s.cooldown-dt
 if s.inputs.fire and s.cooldown<=0 then
  if #s.bullets<C.maxBullets then s.bullets[#s.bullets+1]={x=s.x,y=s.y+22,element=s.element} end
  s.cooldown=C.fireInterval
 end
 for _,e in ipairs(s.enemies) do
  Combat.decay(e,dt,s.time)
  if e.hp>0 then
   if (e.frozenUntil or 0)<=s.time then e.y=e.y-e.speed*dt end
   if (e.burningUntil or 0)>s.time and s.time>=(e.nextBurn or math.huge) then
    e.nextBurn=e.nextBurn+0.25;area(s,e.x,e.y,45,'burning','pyro')
   end
   if (e.ecUntil or 0)>s.time and s.time>=(e.nextEC or math.huge) then
    e.nextEC=e.nextEC+1
    if (e.ecHydro or 0)>0 and (e.ecElectro or 0)>0 then
     e.ecHydro=math.max(0,e.ecHydro-0.4);e.ecElectro=math.max(0,e.ecElectro-0.4)
     if allowedDamage(e,'electrocharged',s.time) then
      deal(s,e,Combat.transformative(C.stats,e,'electro','electrocharged'),'electro','electrocharged',false,true)
      effect(s,'electrocharged',e.x,e.y,'electro',100)
      for _,other in ipairs(s.enemies) do
       if other~=e and other.hp>0 and other.aura=='hydro' and (other.x-e.x)^2+(other.y-e.y)^2<=150*150 and allowedDamage(other,'electrocharged',s.time) then
        deal(s,other,Combat.transformative(C.stats,other,'electro','electrocharged'),'electro','electrocharged',false,true)
       end
      end
     end
    end
   end
  end
 end
 for i=#s.shards,1,-1 do
  local shard=s.shards[i];shard.age=shard.age+dt;shard.y=shard.y-80*dt
  if (s.x-shard.x)^2+(s.y-shard.y)^2<36*36 then
   s.shield=shard.strength;s.shieldElement=shard.element;s.shieldUntil=s.time+15
   effect(s,'crystallize',s.x,s.y,shard.element,45);event(s,'shield_pickup',shard.element);table.remove(s.shards,i)
  elseif shard.age>=shard.life or shard.y<0 then table.remove(s.shards,i) end
 end
 for i=#s.cores,1,-1 do
  local core=s.cores[i];core.age=core.age+dt;core.y=math.max(10,core.y-35*dt)
  if core.age>=6 then table.remove(s.cores,i);coreBurst(s,core,'bloom') end
  if s.phase~='running' then return end
 end
 for i=#s.bullets,1,-1 do
  local b=s.bullets[i];local before=b.y;local removed=false
  if b.homing then
   b.age=b.age+dt
   local target=nil
   for _,e in ipairs(s.enemies) do if e.id==b.targetId and e.hp>0 then target=e;break end end
   if not target then target=nearest(s,b.x,b.y);if target then b.targetId=target.id end end
   if target then
    local dx,dy=target.x-b.x,target.y-b.y;local distance=math.sqrt(dx*dx+dy*dy)
    if distance<=900*dt+target.radius then
     area(s,target.x,target.y,20,'hyperbloom','dendro');removed=true
    else b.x=b.x+dx/distance*900*dt;b.y=b.y+dy/distance*900*dt end
   elseif b.age>1 then removed=true end
  else
   b.y=b.y+C.bulletSpeed*dt
   local coreIndex=nil;local enemyIndex=nil;local nearestY=math.huge
   if b.element=='pyro' or b.element=='electro' then
    for j,core in ipairs(s.cores) do
     if math.abs(b.x-core.x)<=18 and before<=core.y+18 and b.y>=core.y-18 and core.y<nearestY then
      coreIndex=j;nearestY=core.y
     end
    end
   end
   for j,e in ipairs(s.enemies) do
    if e.hp>0 and math.abs(b.x-e.x)<=e.radius+4 and before<=e.y+e.radius and b.y>=e.y-e.radius and e.y<nearestY then
     enemyIndex=j;coreIndex=nil;nearestY=e.y
    end
   end
   if coreIndex then
    local core=table.remove(s.cores,coreIndex);coreBurst(s,core,b.element=='pyro' and 'burgeon' or 'hyperbloom');removed=true
   elseif enemyIndex then hit(s,s.enemies[enemyIndex],b.element);removed=true
   elseif b.y>C.height+30 then removed=true end
  end
  if removed then table.remove(s.bullets,i) end
  if s.phase~='running' then return end
 end
 for _,b in ipairs(s.pendingSeekers) do
  if #s.bullets>=C.maxBullets then table.remove(s.bullets,1) end
  s.bullets[#s.bullets+1]=b
 end
 s.pendingSeekers={}
 -- Single cleanup owns removals; AoE never mutates the enemy array while iterating.
 for i=#s.enemies,1,-1 do
  local e=s.enemies[i]
  if e.hp<=0 then table.remove(s.enemies,i)
  elseif e.y<0 then table.remove(s.enemies,i);s.missed=s.missed+1;damage(s,'escape')
  elseif (e.x-s.x)^2+(e.y-s.y)^2<(e.radius+C.playerRadius)^2 then
   table.remove(s.enemies,i);s.missed=s.missed+1;damage(s,'collision')
  end
  if s.phase~='running' then return end
 end
 if s.phase~='running' then return end
 if s.spawned==C.total and #s.enemies==0 then
  if s.kills==C.total then s.phase='victory';event(s,'victory') else s.phase='defeat';event(s,'defeat') end
 end
end
function Game.step(s,dt)
 if not finite(dt) or dt<0 then return false end
 if s.phase~='running' then return true end
 dt=math.min(dt,0.25)
 while dt>0.00000001 and s.phase=='running' do local d=math.min(dt,1/60);tick(s,d);dt=dt-d end
 return true
end
function Game.drainEvents(s) local events=s.events;s.events={};return events end

-- Official-API adapter: references documented in spec/API-SOURCES.md.
-- Concatenated after game-core.lua by scripts/build-game.py; no require path ambiguity.
local state=Game.new()
local root=script.object
local views={}
local elapsedLog=0
local lastPhase=''
local settlementSent=false
local function control(name)
  local value=root:GetChild(name)
  assert(value~=nil,'Missing UI control '..name)
  return value
end
local function colour(r,g,b,a) return Color(r,g,b,a or 255) end
local white=colour(236,229,216)
local elementInfo={
  pyro={name='火',id=103009,r=255,g=155,b=112},cryo={name='冰',id=103010,r=153,g=255,b=255},
  hydro={name='水',id=103013,r=80,g=192,b=255},electro={name='雷',id=103008,r=205,g=154,b=248},
  anemo={name='风',id=103014,r=128,g=255,b=215},geo={name='岩',id=103012,r=255,g=223,b=119},
  dendro={name='草',id=103011,r=166,g=231,b=80},physical={name='物理',id=102034,r=236,g=229,b=216}}
local reactionNames={melt='融化',vaporize='蒸发',overload='超载',electrocharged='感电',
  superconduct='超导',freeze='冻结',swirl='扩散',crystallize='结晶',burning='燃烧',
  bloom='绽放',rupture='草原核迸发',hyperbloom='超绽放',burgeon='烈绽放',
  quicken='原激化',aggravate='超激化',spread='蔓激化',shatter='碎冰'}
local hints={pyro='火 + 雷 → 超载\n爆炸范围伤害与击退',cryo='冰 + 水 → 冻结\n阻止敌人移动',
  hydro='水 + 草 → 绽放\n生成可被火、雷触发的草原核',electro='雷 + 草原核 → 超绽放\n追击附近敌人',
  anemo='风 + 火 / 水 / 雷 / 冰 → 扩散\n向周围传播元素与伤害',geo='岩 + 火 / 水 / 雷 / 冰 → 结晶\n拾取晶片获得护盾',
  dendro='草 + 雷 → 原激化\n继续雷 / 草攻击触发激化增伤'}
local function info(element) return elementInfo[element] or elementInfo.dendro end
local function tint(element,alpha)
  local c=info(element);return colour(c.r,c.g,c.b,alpha or 255)
end
local function reactionTint(name,element,alpha)
  if name=='melt' then return colour(255,192,122,alpha or 255) end
  if name=='vaporize' then return colour(235,210,171,alpha or 255) end
  if name=='overload' then return colour(255,130,112,alpha or 255) end
  if name=='swirl' then return tint('anemo',alpha) end
  if name=='crystallize' then return tint('geo',alpha) end
  return tint(element,alpha)
end
local function setImage(view,id)
  if view.imageId~=id then view:SetImage(Enum.ImageSource.StaticReference,id) end
end
local function drain()
  for _,e in ipairs(Game.drainEvents(state)) do print('EV_EVENT',e.kind,e.detail) end
end
local function dispatch(action,down)
  if action=='primary' then action=state.phase=='ready' and 'start' or 'switch' end
  local accepted=Game.input(state,action,down)
  if action=='restart' and accepted then settlementSent=false end
  drain()
  return true
end
local function render()
  views.Player.anchoredPositionX=state.x-320
  views.Player.anchoredPositionY=state.y-300+math.sin(state.time*4)*2
  views.PlayerGlow.anchoredPositionX=state.x-320
  views.PlayerGlow.anchoredPositionY=state.y-300
  views.PlayerGlow.imageColor=state.damageFlash>0 and colour(255,90,100,170) or colour(90,205,186,60)
  views.Flame.anchoredPositionX=state.x-320
  views.Flame.anchoredPositionY=state.y-340
  setImage(views.Flame,info(state.element).id)
  setImage(views.ElementIcon,info(state.element).id)
  for _,element in ipairs({'pyro','cryo','hydro','electro','anemo','geo','dendro'}) do
    views['Element_'..element..'Selected']:SetVisible(state.element==element)
  end
  for i=1,12 do
    local e=state.enemies[i]
    local v=views['Enemy'..i];local ring=views['Aura'..i]
    local track=views['EnemyTrack'..i];local health=views['EnemyHP'..i]
    v:SetVisible(e~=nil);ring:SetVisible(e~=nil and e.aura~=nil)
    track:SetVisible(e~=nil);health:SetVisible(e~=nil)
    local ice=views['Frozen'..i];ice:SetVisible(e~=nil and (e.frozenUntil or 0)>state.time)
    if e then
      v.anchoredPositionX=e.x-320;v.anchoredPositionY=e.y-300
      v.imageColor=e.armored and colour(220,197,159) or white
      setImage(v,e.armored and 102036 or 102034)
      v:SetSizeDelta(e.kind=='armored' and 48 or 40,e.kind=='armored' and 48 or 40)
      ring.anchoredPositionX=e.x-320;ring.anchoredPositionY=e.y-253
      if e.aura then setImage(ring,info(e.aura).id) end
      ice.anchoredPositionX=e.x-320;ice.anchoredPositionY=e.y-300
      track.anchoredPositionX=e.x-320;track.anchoredPositionY=e.y-270
      health.anchoredPositionX=e.x-320;health.anchoredPositionY=e.y-270
      health.fillAmount=math.max(0,e.hp/e.maxHP)
    end
  end
  for i=1,32 do
    local b=state.bullets[i];local v=views['Bullet'..i];v:SetVisible(b~=nil)
    if b then
      v.anchoredPositionX=b.x-320;v.anchoredPositionY=b.y-300
      v.imageColor=tint(b.element)
    end
  end
  for i=1,Game.config.maxDamageNumbers do
    local n=state.damageNumbers[i];local v=views['Damage'..i];local reaction=views['Melt'..i]
    local showName=n~=nil and (n.reaction~=nil or n.melt)
    if showName then
      -- A direct hit, reaction trigger, and splash can share one event. Keep
      -- all damage numbers, but label the final instance once per target.
      for j=i+1,#state.damageNumbers do
        local later=state.damageNumbers[j]
        if later.targetKey==n.targetKey and later.reaction==n.reaction and math.abs(later.age-n.age)<0.1 then
          showName=false;break
        end
      end
    end
    v:SetVisible(n~=nil and n.amount>0);reaction:SetVisible(showName)
    if n then
      local alpha=math.floor(255*math.min(1,(n.life-n.age)/0.28))
      local x=n.x-320+(n.id%2==0 and 32 or -32)
      local y=n.y-270+n.age*58
      v.anchoredPositionX=x;v.anchoredPositionY=y
      v.text=tostring(math.floor(n.amount+0.5));v.fontSize=n.critical and 40 or 29
      v.fontColor=tint(n.element,alpha)
      local pop=1+0.18*math.max(0,1-n.age/0.12);v:SetLocalScale(pop,pop,1)
      reaction.anchoredPositionX=x;reaction.anchoredPositionY=y+38
      reaction.text=reactionNames[n.reaction or 'melt'] or ''
      reaction.fontColor=reactionTint(n.reaction,n.element,alpha)
    end
  end
  for i=1,24 do
    local fx=state.effects and state.effects[i];local ring=views['Effect'..i];local mark=views['EffectMark'..i]
    ring:SetVisible(fx~=nil);mark:SetVisible(fx~=nil)
    if fx then
      local ratio=math.min(1,fx.age/fx.life);local alpha=math.floor(160*(1-ratio))
      ring.anchoredPositionX=fx.x-320;ring.anchoredPositionY=fx.y-300
      local diameter=2*(fx.radius or 80)
      ring:SetSizeDelta(20+ratio*(diameter-20),20+ratio*(diameter-20));ring.imageColor=tint(fx.element,alpha)
      mark.anchoredPositionX=fx.x-320;mark.anchoredPositionY=fx.y-300
      setImage(mark,info(fx.element).id);mark.imageColor=colour(255,255,255,math.floor(220*(1-ratio)))
    end
  end
  for i=1,5 do
    local c=state.cores and state.cores[i];local v=views['Core'..i];v:SetVisible(c~=nil)
    if c then v.anchoredPositionX=c.x-320;v.anchoredPositionY=c.y-300 end
  end
  for i=1,8 do
    local c=state.shards and state.shards[i];local v=views['Shard'..i];v:SetVisible(c~=nil)
    if c then v.anchoredPositionX=c.x-320;v.anchoredPositionY=c.y-300;v.imageColor=tint(c.element) end
  end
  views.ShieldRing:SetVisible((state.shield or 0)>0)
  views.ShieldRing.anchoredPositionX=state.x-320;views.ShieldRing.anchoredPositionY=state.y-300
  views.ShieldRing.imageColor=tint(state.shieldElement or 'geo',165)
  views.ShieldText.text=(state.shield or 0)>0 and string.format('结晶护盾  %.0f',state.shield) or ''
  views.Hud.text=string.format('击败敌人  %02d / 12',state.kills)
  views.HealthText.text=string.format('%.0f / %d',state.hp,Game.config.maxHP)
  views.HealthFill.fillAmount=state.hp/Game.config.maxHP
  views.Element.text=info(state.element).name..'元素攻击'
  views.Element.fontColor=tint(state.element)
  views.ReactionHint.text=hints[state.element]
  views.Reaction.text=state.lastReaction>0 and (reactionNames[state.lastReactionName] or '融化') or '组合元素，触发反应'
  views.Reaction.fontColor=state.lastReaction>0 and reactionTint(state.lastReactionName,state.lastReactionElement) or colour(165,176,191)
  local text=''
  if state.phase=='ready' then text='派蒙，准备出发！\n点击「开始挑战」或按 1'
  elseif state.phase=='paused' then text='已暂停\n按 2 或点击「暂停」继续'
  elseif state.phase=='victory' then text='挑战达成\n派蒙守住了这片星海！'
  elseif state.phase=='defeat' then text='挑战失败\n按 3 再次挑战' end
  views.Overlay.text=text;views.Overlay:SetVisible(text~='')
  views.OverlayBack:SetVisible(text~='');views.OverlayFrame:SetVisible(text~='')
  views.StartLabel.text=state.phase=='ready' and '1  开始挑战' or '1  切换元素'
  views.StateLabel.text=string.format('%s | x=%.0f y=%.0f | HP=%.0f | K=%d | R=%d',state.phase,state.x,state.y,state.hp,state.kills,state.reactions)
  if state.phase~=lastPhase then print('EV_PHASE',state.phase);lastPhase=state.phase end
end
local function key(event,action,down)
  root:AddKeyEventListener(event,function() return dispatch(action,down) end)
end
local function click(name,action)
  control(name):AddCursorEventListener(Enum.CursorEventType.CursorClick,function() dispatch(action,true);render() end)
end
function OnStart()
  for _,name in ipairs({'Player','PlayerGlow','Flame','Hud','Element','ElementIcon','Reaction',
    'Overlay','OverlayBack','OverlayFrame','StartLabel','StateLabel','HealthFill','HealthText',
    'ReactionHint','ShieldRing','ShieldText'}) do views[name]=control(name) end
  for _,element in ipairs({'pyro','cryo','hydro','electro','anemo','geo','dendro'}) do
    views['Element_'..element..'Selected']=control('Element_'..element..'Selected')
    click('Element_'..element..'Button','select_'..element)
  end
  for i=1,12 do
    for _,prefix in ipairs({'Enemy','Aura','EnemyTrack','EnemyHP','Frozen'}) do views[prefix..i]=control(prefix..i) end
  end
  for i=1,32 do views['Bullet'..i]=control('Bullet'..i) end
  for i=1,Game.config.maxDamageNumbers do views['Damage'..i]=control('Damage'..i);views['Melt'..i]=control('Melt'..i) end
  for i=1,24 do views['Effect'..i]=control('Effect'..i);views['EffectMark'..i]=control('EffectMark'..i) end
  for i=1,5 do views['Core'..i]=control('Core'..i) end
  for i=1,8 do views['Shard'..i]=control('Shard'..i) end
  key(Enum.KeyEventType.KeyboardCraftspersonKey1Down,'primary',true)
  key(Enum.KeyEventType.KeyboardCraftspersonKey2Down,'pause',true)
  key(Enum.KeyEventType.KeyboardCraftspersonKey3Down,'restart',true)
  key(Enum.KeyEventType.KeyboardMoveLeftKeyDown,'left',true)
  key(Enum.KeyEventType.KeyboardMoveLeftKeyUp,'left',false)
  key(Enum.KeyEventType.KeyboardMoveRightKeyDown,'right',true)
  key(Enum.KeyEventType.KeyboardMoveRightKeyUp,'right',false)
  key(Enum.KeyEventType.KeyboardMoveForwardKeyDown,'up',true)
  key(Enum.KeyEventType.KeyboardMoveForwardKeyUp,'up',false)
  key(Enum.KeyEventType.KeyboardMoveBackwardKeyDown,'down',true)
  key(Enum.KeyEventType.KeyboardMoveBackwardKeyUp,'down',false)
  key(Enum.KeyEventType.KeyboardNormalAttackKeyDown,'fire',true)
  key(Enum.KeyEventType.KeyboardNormalAttackKeyUp,'fire',false)
  click('StartButton','primary');click('PauseButton','pause');click('RestartButton','restart')
  for _,direction in ipairs({'Left','Right','Up','Down'}) do
    local action=string.lower(direction)
    control(direction..'Button'):AddCursorEventListener(Enum.CursorEventType.CursorDown,function() dispatch(action,true) end)
    control(direction..'Button'):AddCursorEventListener(Enum.CursorEventType.CursorUp,function() dispatch(action,false) end)
    control(direction..'Button'):AddCursorEventListener(Enum.CursorEventType.CursorExit,function() dispatch(action,false) end)
  end
  control('FireButton'):AddCursorEventListener(Enum.CursorEventType.CursorDown,function() dispatch('fire',true) end)
  control('FireButton'):AddCursorEventListener(Enum.CursorEventType.CursorUp,function() dispatch('fire',false) end)
  control('FireButton'):AddCursorEventListener(Enum.CursorEventType.CursorExit,function() dispatch('fire',false) end)
  local w,h=game.GetUICanvasSize()
  local scale=math.min(w/1600,h/900)
  root:SetLocalScale(scale,scale,1)
  render();print('EV_READY');script:EnableUpdate(true)
end
function OnUpdate(dt)
  Game.step(state,dt);drain();render()
  elapsedLog=elapsedLog+dt
  if elapsedLog>=1 then print('EV_STATE',views.StateLabel.text);elapsedLog=0 end
  if not settlementSent and (state.phase=='victory' or state.phase=='defeat') then
    settlementSent=true
    if state.phase=='victory' then
      print('EV_WIN');game.ServerSignal('EV_win'):SendSignal()
    else
      print('EV_LOSE');game.ServerSignal('EV_lose'):SendSignal()
    end
  end
end
function OnDisable()
  for _,action in ipairs({'left','right','up','down','fire'}) do Game.input(state,action,false) end
end
