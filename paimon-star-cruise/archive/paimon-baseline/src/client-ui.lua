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
