-- Deterministic single-player flight rules, with scoped Combat model defined first.
-- Flight stats are original; damage formulas are sourced in spec/COMBAT-SOURCES.md.
local Game = {}
local C = { width=640, height=600, speed=300, bulletSpeed=620, fireInterval=0.22,
            total=12, spawnInterval=1.8, maxBullets=32, playerRadius=15,
            maxHP=3000, collisionDamage=1000, maxDamageNumbers=24,
            stats={level=90,attack=1000,talentMultiplier=0.8,damageBonus=0,
              critRate=0.25,critDamage=0.5,mastery=0} }
Game.config = C
local function clamp(x, lo, hi) return math.max(lo, math.min(hi, x)) end
local function finite(x) return type(x)=='number' and x==x and x~=math.huge and x~=-math.huge end
local function event(s, kind, detail)
  s.events[#s.events+1] = {kind=kind, detail=detail or ''}
end
function Game.new()
  return {phase='ready', x=320, y=65, hp=C.maxHP, kills=0, missed=0, spawned=0,
    element='pyro', reactions=0, time=0, nextSpawn=0.4, cooldown=0,
    bullets={}, enemies={}, inputs={left=false,right=false,up=false,down=false,fire=false},
    events={}, lastReaction=0, damageFlash=0,damageNumbers={},hitSerial=0,rng=20261113}
end
function Game.input(s, action, down)
  if type(s)~='table' or type(action)~='string' then return false end
  if action=='start' and down==true then
    if s.phase=='ready' then s.phase='running'; event(s,'start'); return true end
    return false
  end
  if action=='restart' and down==true then
    local fresh=Game.new()
    for k in pairs(s) do s[k]=nil end
    for k,v in pairs(fresh) do s[k]=v end
    event(s,'restart'); return true
  end
  if action=='pause' and down==true then
    if s.phase=='running' then s.phase='paused'; event(s,'pause'); return true end
    if s.phase=='paused' then s.phase='running'; event(s,'resume'); return true end
    return false
  end
  if action=='switch' and down==true and s.phase=='running' then
    s.element=s.element=='pyro' and 'cryo' or 'pyro'; event(s,'element',s.element); return true
  end
  if s.inputs[action]~=nil and type(down)=='boolean' then
    s.inputs[action]=down; return true
  end
  return false
end
local function damage(s, reason)
  s.hp=math.max(0,s.hp-C.collisionDamage); s.damageFlash=0.25; event(s,'damage',reason)
  if s.hp==0 then s.phase='defeat'; event(s,'defeat') end
end
local function hit(s, e, element)
  local melt,applied=Combat.apply(e,element,s.time)
  local critical=Combat.rollCritical(s,C.stats.critRate)
  local result=Combat.calculate(C.stats,e,element,melt,critical)
  if melt then
    s.reactions=s.reactions+1; s.lastReaction=0.75; event(s,'melt',tostring(e.id))
  end
  e.hp=e.hp-result.amount
  s.hitSerial=s.hitSerial+1
  if #s.damageNumbers>=C.maxDamageNumbers then table.remove(s.damageNumbers,1) end
  s.damageNumbers[#s.damageNumbers+1]={id=s.hitSerial,x=e.x,y=e.y,age=0,life=0.95,
    amount=result.amount,element=element,critical=critical,melt=melt,applied=applied}
  event(s,'hit',element..':'..tostring(math.floor(result.amount+0.5))..':'..
    (critical and 'critical' or 'normal')..':'..(melt and 'melt' or 'direct'))
  if e.hp<=0 then
    s.kills=s.kills+1; event(s,'kill',e.kind..':'..tostring(e.id))
  end
end
local function tick(s,dt)
  s.time=s.time+dt
  s.lastReaction=math.max(0,s.lastReaction-dt)
  s.damageFlash=math.max(0,s.damageFlash-dt)
  for i=#s.damageNumbers,1,-1 do
    local n=s.damageNumbers[i];n.age=n.age+dt
    if n.age>=n.life then table.remove(s.damageNumbers,i) end
  end
  local ix=(s.inputs.right and 1 or 0)-(s.inputs.left and 1 or 0)
  local iy=(s.inputs.up and 1 or 0)-(s.inputs.down and 1 or 0)
  local norm=math.sqrt(ix*ix+iy*iy); if norm>0 then ix=ix/norm;iy=iy/norm end
  s.x=clamp(s.x+ix*C.speed*dt,20,C.width-20)
  s.y=clamp(s.y+iy*C.speed*dt,25,C.height-25)
  if s.spawned<C.total and s.time>=s.nextSpawn then
    s.spawned=s.spawned+1
    -- One enemy at a time initially, then overlaps; lane sequence is repeatable.
    local lanes={320,160,480,320,480,160,320,160,480,320,480,160}
    local armored=s.spawned%2==0
    s.enemies[#s.enemies+1]={id=s.spawned,kind=armored and 'armored' or 'scout',
      x=lanes[s.spawned],y=550,hp=armored and 2000 or 1000,maxHP=armored and 2000 or 1000,
      armored=armored,level=90,resistance=armored and 0.3 or 0.1,
      speed=armored and 58 or 78,aura=nil,gauge=0,icd={},radius=armored and 25 or 20}
    s.nextSpawn=s.nextSpawn+C.spawnInterval
    event(s,'spawn',tostring(s.spawned))
  end
  s.cooldown=s.cooldown-dt
  if s.inputs.fire and s.cooldown<=0 then
    if #s.bullets<C.maxBullets then
      s.bullets[#s.bullets+1]={x=s.x,y=s.y+22,element=s.element}
    end
    s.cooldown=C.fireInterval
  end
  for i=#s.enemies,1,-1 do
    local e=s.enemies[i]
    e.y=e.y-e.speed*dt
    Combat.decay(e,dt)
    if e.y<0 then
      table.remove(s.enemies,i);s.missed=s.missed+1;damage(s,'escape')
    elseif (e.x-s.x)^2+(e.y-s.y)^2<(e.radius+C.playerRadius)^2 then
      table.remove(s.enemies,i);s.missed=s.missed+1;damage(s,'collision')
    end
    if s.phase~='running' then return end
  end
  for i=#s.bullets,1,-1 do
    local b=s.bullets[i];local before=b.y;b.y=b.y+C.bulletSpeed*dt
    local nearest=nil
    for j,e in ipairs(s.enemies) do
      if math.abs(b.x-e.x)<=e.radius+4 and before<=e.y+e.radius and b.y>=e.y-e.radius then
        if nearest==nil or e.y<s.enemies[nearest].y then nearest=j end
      end
    end
    if nearest then
      local e=s.enemies[nearest];hit(s,e,b.element)
      if e.hp<=0 then table.remove(s.enemies,nearest) end
      table.remove(s.bullets,i)
    elseif b.y>C.height+30 then table.remove(s.bullets,i) end
  end
  if s.spawned==C.total and #s.enemies==0 then
    -- Clearing every invader wins; any escape left alive is a failed interception.
    if s.kills==C.total then s.phase='victory';event(s,'victory')
    else s.phase='defeat';event(s,'defeat') end
  end
end
function Game.step(s,dt)
  if not finite(dt) or dt<0 then return false end
  if s.phase~='running' then return true end
  -- Bounded catch-up: preserve <= 250 ms, drop stall excess; no teleport collisions.
  dt=math.min(dt,0.25)
  while dt>0.00000001 and s.phase=='running' do
    local d=math.min(dt,1/60);tick(s,d);dt=dt-d
  end
  return true
end
function Game.drainEvents(s)
  local events=s.events;s.events={};return events
end
