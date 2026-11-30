-- Generated; edit src/game-core.lua and src/client-ui.lua.
-- Deterministic single-player rules. No engine globals, clocks, random or test hooks.
-- Melt is a custom game mechanic, not a claim of native engine elemental combat.
local Game = {}
local C = { width=640, height=600, speed=300, bulletSpeed=620, fireInterval=0.22,
            total=12, spawnInterval=1.8, maxBullets=32, playerRadius=15 }
Game.config = C
local function clamp(x, lo, hi) return math.max(lo, math.min(hi, x)) end
local function finite(x) return type(x)=='number' and x==x and x~=math.huge and x~=-math.huge end
local function event(s, kind, detail)
  s.events[#s.events+1] = {kind=kind, detail=detail or ''}
end
function Game.new()
  return {phase='ready', x=320, y=65, hp=3, kills=0, missed=0, spawned=0,
    element='pyro', reactions=0, time=0, nextSpawn=0.4, cooldown=0,
    bullets={}, enemies={}, inputs={left=false,right=false,up=false,down=false,fire=false},
    events={}, lastReaction=0, damageFlash=0}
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
  s.hp=math.max(0,s.hp-1); s.damageFlash=0.25; event(s,'damage',reason)
  if s.hp==0 then s.phase='defeat'; event(s,'defeat') end
end
local function hit(s, e, element)
  local amount=e.armored and 1 or 2
  if e.aura~=nil and e.aura~=element then
    amount=amount+4; e.armored=false; e.aura=nil; e.auraTime=0
    s.reactions=s.reactions+1; s.lastReaction=0.75; event(s,'melt',tostring(e.id))
  else
    e.aura=element; e.auraTime=3
  end
  e.hp=e.hp-amount
  if e.hp<=0 then
    s.kills=s.kills+1; event(s,'kill',e.kind..':'..tostring(e.id))
  end
end
local function tick(s,dt)
  s.time=s.time+dt
  s.lastReaction=math.max(0,s.lastReaction-dt)
  s.damageFlash=math.max(0,s.damageFlash-dt)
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
      x=lanes[s.spawned],y=580,hp=armored and 8 or 4,armored=armored,
      speed=armored and 58 or 78,aura=nil,auraTime=0,radius=armored and 25 or 20}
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
    e.auraTime=math.max(0,e.auraTime-dt);if e.auraTime==0 then e.aura=nil end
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
local pyro=colour(255,126,74)
local cryo=colour(90,218,250)
local white=colour(235,244,250)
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
  views.Player.anchoredPositionY=state.y-300
  views.Player.imageColor=state.damageFlash>0 and colour(255,90,100) or white
  views.Flame.anchoredPositionX=state.x-320
  views.Flame.anchoredPositionY=state.y-326
  views.Flame.imageColor=state.element=='pyro' and pyro or cryo
  for i=1,12 do
    local e=state.enemies[i]
    local v=views['Enemy'..i];local ring=views['Aura'..i]
    v:SetVisible(e~=nil);ring:SetVisible(e~=nil and e.aura~=nil)
    if e then
      v.anchoredPositionX=e.x-320;v.anchoredPositionY=e.y-300
      v.imageColor=e.armored and colour(176,140,255) or colour(255,105,120)
      v:SetSizeDelta(e.kind=='armored' and 45 or 32,e.kind=='armored' and 42 or 30)
      ring.anchoredPositionX=e.x-320;ring.anchoredPositionY=e.y-300
      ring.imageColor=e.aura=='pyro' and pyro or cryo
    end
  end
  for i=1,32 do
    local b=state.bullets[i];local v=views['Bullet'..i];v:SetVisible(b~=nil)
    if b then
      v.anchoredPositionX=b.x-320;v.anchoredPositionY=b.y-300
      v.imageColor=b.element=='pyro' and pyro or cryo
    end
  end
  views.Hud.text=string.format('装甲  %d / 3       击落  %02d / 12',state.hp,state.kills)
  views.Element.text=state.element=='pyro' and '火焰弹  /  PYRO' or '冰霜弹  /  CRYO'
  views.Element.fontColor=state.element=='pyro' and pyro or cryo
  views.Reaction.text=state.lastReaction>0 and '融化！破甲 + 额外伤害' or '火 + 冰  →  融化破甲'
  views.Reaction.fontColor=state.lastReaction>0 and colour(255,220,120) or colour(140,163,183)
  local text=''
  if state.phase=='ready' then text='元素回路\n点击「出击」或按 1 开始'
  elseif state.phase=='paused' then text='已暂停\n按 2 或点击「暂停」继续'
  elseif state.phase=='victory' then text='空域肃清 · 胜利\n全部 12 架敌机已击落'
  elseif state.phase=='defeat' then text='拦截失败\n按 3 或点击「重开」重试' end
  views.Overlay.text=text;views.Overlay:SetVisible(text~='')
  views.StartLabel.text=state.phase=='ready' and '1  出击' or '1  切换元素'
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
  for _,name in ipairs({'Player','Flame','Hud','Element','Reaction','Overlay','StartLabel','StateLabel'}) do views[name]=control(name) end
  for i=1,12 do views['Enemy'..i]=control('Enemy'..i);views['Aura'..i]=control('Aura'..i) end
  for i=1,32 do views['Bullet'..i]=control('Bullet'..i) end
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
