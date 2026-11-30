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
