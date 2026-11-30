-- Generated; edit src/combat.lua, src/game-core.lua and src/client-ui.lua.
-- Scoped Genshin damage / 1U Pyro-Cryo model. See spec/COMBAT-SOURCES.md.
-- Lua reproduction; this does not call the native game's combat engine.
local Combat = {}
function Combat.resistanceMultiplier(resistance)
  if resistance < 0 then return 1-resistance/2 end
  if resistance < 0.75 then return 1-resistance end
  return 1/(4*resistance+1)
end
function Combat.calculate(stats,target,element,melt,critical)
  local def=(stats.level+100)/((stats.level+100)+(target.level+100)*
    (1-math.min(0.9,stats.defenseReduction or 0))*(1-(stats.defenseIgnore or 0)))
  local res=Combat.resistanceMultiplier(target.resistance-(stats.resistanceReduction or 0))
  local amplify=1
  if melt then
    amplify=(element=='pyro' and 2 or 1.5)*
      (1+2.78*stats.mastery/(stats.mastery+1400)+(stats.reactionBonus or 0))
  end
  local base=stats.attack*stats.talentMultiplier
  local amount=base*(1+stats.damageBonus)*(critical and (1+stats.critDamage) or 1)*def*res*amplify
  return {amount=amount,base=base,defense=def,resistance=res,amplify=amplify,critical=critical}
end
function Combat.decay(target,dt)
  if target.aura then
    target.gauge=math.max(0,target.gauge-dt/11.875)
    if target.gauge<=0.0000001 then target.aura=nil;target.gauge=0 end
  end
end
-- The two flight weapons use separate standard ICD groups, per target.
-- Time rule resets the hit counter; hit rule never resets the timer.
function Combat.apply(target,element,now)
  target.icd=target.icd or {}
  local group=target.icd[element]
  local applies=false
  if group==nil or now-group.start>=2.5-0.0000001 then
    group={start=now,hits=1};target.icd[element]=group;applies=true
  else
    group.hits=group.hits+1
    applies=group.hits<=24 and (group.hits-1)%3==0
  end
  if not applies then return false,false end
  if target.aura~=nil and target.aura~=element then
    target.gauge=math.max(0,target.gauge-(element=='pyro' and 2 or 0.5))
    if target.gauge<=0.0000001 then target.aura=nil;target.gauge=0 end
    return true,true
  end
  target.aura=element;target.gauge=0.8 -- 1U application, aura tax; refresh, never add.
  return false,true
end
function Combat.rollCritical(state,rate)
  -- Fixed-seed Park-Miller RNG for reproducible replays, independent of frame rate.
  -- Force floating arithmetic so Fengari's 32-bit integers cannot overflow.
  state.rng=(state.rng*16807.0)%2147483647
  return (state.rng-1)/2147483646<rate
end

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
local pyro=colour(255,155,112)
local cryo=colour(153,255,255)
local white=colour(236,229,216)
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
  setImage(views.Flame,state.element=='pyro' and 103009 or 103010)
  setImage(views.ElementIcon,state.element=='pyro' and 103009 or 103010)
  for i=1,12 do
    local e=state.enemies[i]
    local v=views['Enemy'..i];local ring=views['Aura'..i]
    local track=views['EnemyTrack'..i];local health=views['EnemyHP'..i]
    v:SetVisible(e~=nil);ring:SetVisible(e~=nil and e.aura~=nil)
    track:SetVisible(e~=nil);health:SetVisible(e~=nil)
    if e then
      v.anchoredPositionX=e.x-320;v.anchoredPositionY=e.y-300
      v.imageColor=e.armored and colour(220,197,159) or white
      setImage(v,e.armored and 102036 or 102034)
      v:SetSizeDelta(e.kind=='armored' and 48 or 40,e.kind=='armored' and 48 or 40)
      ring.anchoredPositionX=e.x-320;ring.anchoredPositionY=e.y-253
      if e.aura then setImage(ring,e.aura=='pyro' and 103009 or 103010) end
      track.anchoredPositionX=e.x-320;track.anchoredPositionY=e.y-270
      health.anchoredPositionX=e.x-320;health.anchoredPositionY=e.y-270
      health.fillAmount=math.max(0,e.hp/e.maxHP)
    end
  end
  for i=1,32 do
    local b=state.bullets[i];local v=views['Bullet'..i];v:SetVisible(b~=nil)
    if b then
      v.anchoredPositionX=b.x-320;v.anchoredPositionY=b.y-300
      v.imageColor=b.element=='pyro' and pyro or cryo
    end
  end
  for i=1,Game.config.maxDamageNumbers do
    local n=state.damageNumbers[i];local v=views['Damage'..i];local reaction=views['Melt'..i]
    v:SetVisible(n~=nil);reaction:SetVisible(n~=nil and n.melt)
    if n then
      local alpha=math.floor(255*math.min(1,(n.life-n.age)/0.28))
      local x=n.x-320+(n.id%2==0 and 32 or -32)
      local y=n.y-270+n.age*58
      v.anchoredPositionX=x;v.anchoredPositionY=y
      v.text=tostring(math.floor(n.amount+0.5));v.fontSize=n.critical and 40 or 29
      v.fontColor=n.element=='pyro' and colour(255,155,112,alpha) or colour(153,255,255,alpha)
      local pop=1+0.18*math.max(0,1-n.age/0.12);v:SetLocalScale(pop,pop,1)
      reaction.anchoredPositionX=x;reaction.anchoredPositionY=y+38
      reaction.fontColor=colour(255,192,122,alpha)
    end
  end
  views.Hud.text=string.format('击败敌人  %02d / 12',state.kills)
  views.HealthText.text=string.format('%d / %d',state.hp,Game.config.maxHP)
  views.HealthFill.fillAmount=state.hp/Game.config.maxHP
  views.Element.text=state.element=='pyro' and '火元素攻击' or '冰元素攻击'
  views.Element.fontColor=state.element=='pyro' and pyro or cryo
  views.Reaction.text=state.lastReaction>0 and '融化' or '交替元素，触发融化'
  views.Reaction.fontColor=state.lastReaction>0 and colour(255,192,122) or colour(165,176,191)
  local text=''
  if state.phase=='ready' then text='派蒙，准备出发！\n点击「开始挑战」或按 1'
  elseif state.phase=='paused' then text='已暂停\n按 2 或点击「暂停」继续'
  elseif state.phase=='victory' then text='挑战达成\n派蒙守住了这片星海！'
  elseif state.phase=='defeat' then text='挑战失败\n按 3 再次挑战' end
  views.Overlay.text=text;views.Overlay:SetVisible(text~='')
  views.OverlayBack:SetVisible(text~='');views.OverlayFrame:SetVisible(text~='')
  views.StartLabel.text=state.phase=='ready' and '1  开始挑战' or '1  切换元素'
  views.StateLabel.text=string.format('%s | x=%.0f y=%.0f | HP=%d | K=%d | R=%d',state.phase,state.x,state.y,state.hp,state.kills,state.reactions)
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
    'Overlay','OverlayBack','OverlayFrame','StartLabel','StateLabel','HealthFill','HealthText'}) do views[name]=control(name) end
  for i=1,12 do
    for _,prefix in ipairs({'Enemy','Aura','EnemyTrack','EnemyHP'}) do views[prefix..i]=control(prefix..i) end
  end
  for i=1,32 do views['Bullet'..i]=control('Bullet'..i) end
  for i=1,Game.config.maxDamageNumbers do views['Damage'..i]=control('Damage'..i);views['Melt'..i]=control('Melt'..i) end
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
