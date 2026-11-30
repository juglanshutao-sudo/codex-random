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
