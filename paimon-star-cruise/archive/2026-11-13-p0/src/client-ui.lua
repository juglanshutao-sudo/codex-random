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
