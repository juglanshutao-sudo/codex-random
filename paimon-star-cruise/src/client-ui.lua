-- Bind the gameplay state to native Miliastra controls on the GameRoot.
local state = Game.new()
local views = {}
local deck, arena, briefing, movement, loadout
local mobile = false
local visible = {}
local previousPhase = ""
local lastEventSerial = 0
local elements = {
    pyro={"火",103009,255,155,112,"火 + 雷 → 超载\n范围爆炸与击退"},
    cryo={"冰",103010,153,255,255,"冰 + 水 → 冻结\n阻止敌人移动"},
    hydro={"水",103013,80,192,255,"水 + 草 → 绽放\n生成可被火、雷触发的草原核"},
    electro={"雷",103008,205,154,248,"雷 + 草原核 → 超绽放\n追击附近敌人"},
    anemo={"风",103014,128,255,215,"风 + 火 / 水 / 雷 / 冰 → 扩散\n向周围传播对应元素"},
    geo={"岩",103012,255,223,119,"岩 + 火 / 水 / 雷 / 冰 → 结晶\n拾取晶片获得护盾"},
    dendro={"草",103011,166,231,80,"草 + 雷 → 原激化\n后续雷 / 草攻击获得增伤"},
    physical={"物理",102034,236,229,216,""}
}
local names={melt="融化",vaporize="蒸发",overload="超载",superconduct="超导",electrocharged="感电",
    freeze="冻结",shatter="碎冰",swirl="扩散",crystallize="结晶",burning="燃烧",bloom="绽放",
    rupture="草原核迸发",hyperbloom="超绽放",burgeon="烈绽放",quicken="原激化",aggravate="超激化",spread="蔓激化"}

local function view(name)
    if not views[name] then
        views[name]=deck:GetChild(name) or arena:GetChild(name) or briefing:GetChild(name) or movement:GetChild(name) or loadout:GetChild(name)
    end
    return views[name]
end

local function show(name, flag)
    if visible[name]~=flag then
        view(name):SetVisible(flag)
        visible[name]=flag
    end
end

local function pos(widget,x,y)
    widget.anchoredPositionX=x
    widget.anchoredPositionY=y
end

local function tint(element,alpha)
    local c=elements[element] or elements.physical
    return Color(c[3],c[4],c[5],alpha or 255)
end

local function reactionColor(kind,element,alpha)
    if kind=="overload" then return Color(255,130,112,alpha or 255) end
    if kind=="melt" or kind=="vaporize" then return Color(255,202,149,alpha or 255) end
    if kind=="swirl" then return tint("anemo",alpha) end
    if kind=="crystallize" then return tint("geo",alpha) end
    return tint(element,alpha)
end

local function setImage(widget,id)
    if widget.imageId~=id then widget:SetImage(Enum.ImageSource.StaticReference,id) end
end

local function renderEnemies()
    for i=1,12 do
        local e=state.enemies[i]
        local enemy="Enemy"..i
        local aura="Aura"..i
        local track="EnemyTrack"..i
        local hp="EnemyHP"..i
        local frozen="Frozen"..i
        show(enemy,e~=nil)
        show(track,e~=nil)
        show(hp,e~=nil)
        show(aura,e~=nil and e.aura~=nil)
        local held=e~=nil and (e.frozenUntil or 0)>state.time
        show(frozen,held)
        show("IceEdge"..i,held)
        if e then
            local x,y=e.x-320,e.y-300
            pos(view(enemy),x,y)
            setImage(view(enemy),e.armored and 102036 or 102034)
            view(enemy).imageColor=e.armored and Color(215,191,151) or Color(234,227,219)
            pos(view(track),x,y+28)
            pos(view(hp),x,y+28)
            view(hp).fillAmount=math.max(0,e.hp/e.maxHP)
            if held then
                pos(view(frozen),x,y)
                pos(view("IceEdge"..i),x+17,y-24)
            end
            if e.aura then
                pos(view(aura),x,y+45)
                setImage(view(aura),elements[e.aura][2])
            end
        end
    end
end

local function renderEntities(prefix,list,limit)
    for i=1,limit do
        local name=prefix..i
        local obj=list[i]
        show(name,obj~=nil)
        if obj then
            local item=view(name)
            pos(item,obj.x-320,obj.y-300)
            if obj.element then item.imageColor=tint(obj.element) end
            if prefix=="Bullet" then
                setImage(item,obj.seeker and 103011 or 100004)
                if obj.seeker then item:SetSizeDelta(28,28) else item:SetSizeDelta(12,24) end
            end
        end
    end
end

-- Reserve a lane for the life of each number so a single impact can show
-- both its direct damage and its separate transformative damage legibly.
local popupLanes={{0,21},{66,-6},{66,-42},{-66,-6},{-66,-42},{0,-82}}
local normalLanes={2,3,4,5,6,1}
local accentLanes={1,4,5,2,3,6}
local function popupLane(index,n)
    if not n.uiLane then
        local occupied={}
        for j=1,index-1 do
            local other=state.damageNumbers[j]
            if other.uiLane and math.abs(n.x-other.x)<65 and math.abs(n.y-other.y)<85 then
                occupied[other.uiLane]=true
            end
        end
        n.uiLane=(n.id%#popupLanes)+1
        local preferences=n.damageKind~="direct" and accentLanes or normalLanes
        for _,lane in ipairs(preferences) do
            if not occupied[lane] then n.uiLane=lane;break end
        end
    end
    return popupLanes[n.uiLane]
end

local function renderPopups()
    for i=1,24 do
        local n=state.damageNumbers[i]
        local damage="Damage"..i
        local label="Melt"..i
        show(damage,n~=nil and n.amount>0)
        show(label,n~=nil and n.reaction~=nil)
        if n then
            local alpha=math.floor(255*math.min(1,(n.life-n.age)/0.28))
            local x=math.max(-228,math.min(228,n.x-320))
            local y=math.max(-208,math.min(194,n.y-270))+n.age*30
            if n.amount>0 then
                local item=view(damage)
                local lane=popupLane(i,n)
                -- Keep secondary ticks in one column on the inward side of the hit.
                local towardCenter=x>0 and -1 or 1
                pos(item,x+lane[1]*towardCenter,y+lane[2])
                item.text=tostring(math.floor(n.amount+.5))
                item.fontSize=n.critical and 42 or (n.damageKind~="direct" and 36 or 23)
                item.fontColor=tint(n.element,alpha)
            end
            if n.reaction then
                local item=view(label)
                pos(item,x,y+68)
                item.text=names[n.reaction] or ""
                item.fontColor=reactionColor(n.reaction,n.element,alpha)
            end
        end
        local fx=state.effects[i]
        local ring="Effect"..i
        local mark="EffectMark"..i
        show(ring,fx~=nil)
        show(mark,fx~=nil and fx.kind~="freeze")
        local bright=fx~=nil and (fx.kind=="overload" or fx.kind=="hyperbloom")
        local star,cross="ImpactStar"..i,"ImpactCross"..i
        show(star,bright)
        show(cross,bright)
        if fx then
            local t=math.min(1,fx.age/fx.life)
            local diameter=20+(2*fx.radius-20)*t
            if bright then
                local x,y=fx.x-320,fx.y-300
                local full=fx.kind=="overload" and 82 or 52
                local spread=full*(.73+.55*t)
                pos(view(star),x,y)
                pos(view(cross),x,y)
                view(star):SetSizeDelta(spread,spread)
                view(cross):SetSizeDelta(spread*.77,spread*.77)
                view(star).imageColor=reactionColor(fx.kind,fx.element,math.floor(218*(1-t)))
                view(cross).imageColor=Color(254,251,227,math.floor(196*(1-t)))
            end
            pos(view(ring),fx.x-320,fx.y-300)
            view(ring):SetSizeDelta(diameter,diameter)
            view(ring).imageColor=tint(fx.element,math.floor(160*(1-t)))
            pos(view(mark),fx.x-320,fx.y-300)
            setImage(view(mark),(elements[fx.element] or elements.physical)[2])
            view(mark).imageColor=Color(255,255,255,math.floor(220*(1-t)))
        end
    end
end

local function render()
    local choice=elements[state.element]
    local x,y=state.x-320,state.y-300
    pos(view("Player"),x,y)
    pos(view("PlayerGlow"),x,y)
    view("PlayerGlow").imageColor=state.damageFlash>0 and Color(255,90,100,170) or Color(90,205,186,100)
    pos(view("Flame"),x,y-41)
    setImage(view("Flame"),choice[2])
    setImage(view("ElementIcon"),choice[2])
    for _,element in ipairs(Combat.elements) do
        show("Element_"..element.."Selected",state.element==element)
    end
    renderEnemies()
    renderEntities("Bullet",state.bullets,32)
    renderEntities("Shard",state.shards,8)
    renderEntities("Core",state.cores,5)
    renderPopups()
    show("ShieldRing",state.shield>0)
    if state.shield>0 then
        pos(view("ShieldRing"),x,y)
        view("ShieldRing").imageColor=tint(state.shieldElement,180)
    end
    view("ShieldText").text=state.shield>0 and string.format("结晶护盾  %.0f",state.shield) or ""
    view("Hud").text=string.format("%02d / 12",state.kills)
    view("GoalFill").fillAmount=state.kills/12
    view("Element").text=choice[1].."元素弹"
    view("Element").fontColor=tint(state.element)
    view("ReactionHint").text=choice[6]
    view("HealthFill").fillAmount=state.hp/Game.config.maxHP
    view("HealthText").text=string.format("%.0f / %d",state.hp,Game.config.maxHP)
    view("StateLabel").text=string.format("%s | x=%.0f y=%.0f | HP=%.0f | K=%d | R=%d",state.phase,state.x,state.y,state.hp,state.kills,state.reactions)
    if previousPhase~=state.phase then
        local phase=state.phase
        local ready=phase=="ready"
        local running=phase=="running"
        local paused=phase=="paused"
        local live=running or paused
        local title={ready="星海拦截",paused="挑战暂停",victory="挑战达成",defeat="挑战失败"}
        local subtitle={ready="操控派蒙，拦截 12 名敌人",paused="准备好后继续巡航"}
        local button={ready="开始挑战",paused="继续挑战",victory="再次挑战",defeat="重新挑战"}
        show("Briefing",not running)
        show("Player",not ready)
        show("PlayerGlow",not ready)
        show("Flame",not ready)
        if not running then
            view("Overlay").text=title[phase]
            view("OverlayHint").text=subtitle[phase] or string.format("击败敌人  %d / 12",state.kills)
            view("StartLabel").text=button[phase]
        end
        for _,name in ipairs({"QuestMark","GoalTitle","QuestVerb","Hud","GoalTrack","GoalFill"}) do
            show(name,not ready)
        end
        show("MovePad",mobile and running)
        show("MoveHint",not mobile and live)
        for _,name in ipairs({"FireRing","FireGlyph","FireHint","FireButton"}) do show(name,running) end
        view("FireHint").text=mobile and "按住射击" or "长按普攻"
        show("ReactionHint",ready)
        show("SkillHint",live and not mobile)
        view("SkillHint").text=mobile and "轻触图标切换" or "按 1 切换"
        for _,name in ipairs({"PauseRing","PauseBarL","PauseBarR","PauseButton"}) do show(name,live) end
        for _,name in ipairs({"RestartRing","RestartGlyph","RestartButton"}) do show(name,not ready) end
        show("RestartKey",not ready and not mobile)
        show("PauseKey",live and not mobile)
        view("PauseKey").text=paused and "继续 2" or "暂停 2"
        print("EV_PHASE",state.phase)
        if state.phase=="victory" then game.ServerSignal("EV_win"):SendSignal() end
        if state.phase=="defeat" then game.ServerSignal("EV_lose"):SendSignal() end
        previousPhase=state.phase
    end
    if state.eventSerial<lastEventSerial then lastEventSerial=0 end
    local unread=math.min(#state.events,state.eventSerial-lastEventSerial)
    for i=#state.events-unread+1,#state.events do print("EV_EVENT",state.events[i]) end
    lastEventSerial=state.eventSerial
end

local function key(event,action,down)
    script.object:AddKeyEventListener(event,function()
        Game.input(state,action,down)
        return true
    end)
end

local function cursor(name,event,action,down)
    view(name):AddCursorEventListener(event,function()
        Game.input(state,action,down)
        return true
    end)
end

local function hold(name,action)
    cursor(name,Enum.CursorEventType.CursorDown,action,true)
    cursor(name,Enum.CursorEventType.CursorUp,action,false)
end

function OnStart()
    deck=script.object:GetChild("FlightDeck")
    arena=deck:GetChild("Arena")
    briefing=deck:GetChild("Briefing")
    movement=deck:GetChild("MovePad")
    loadout=deck:GetChild("Loadout")
    local device=game.GetDevice()
    mobile=device==Enum.Device.Mobile or device==Enum.Device.MobileController
    show("TouchHint",mobile)
    local K=Enum.KeyEventType
    key(K.KeyboardCraftspersonKey1Down,"primary",true)
    key(K.KeyboardCraftspersonKey2Down,"pause",true)
    key(K.KeyboardCraftspersonKey3Down,"restart",true)
    key(K.KeyboardMoveLeftKeyDown,"left",true)
    key(K.KeyboardMoveLeftKeyUp,"left",false)
    key(K.KeyboardMoveRightKeyDown,"right",true)
    key(K.KeyboardMoveRightKeyUp,"right",false)
    key(K.KeyboardMoveForwardKeyDown,"up",true)
    key(K.KeyboardMoveForwardKeyUp,"up",false)
    key(K.KeyboardMoveBackwardKeyDown,"down",true)
    key(K.KeyboardMoveBackwardKeyUp,"down",false)
    key(K.KeyboardNormalAttackKeyDown,"fire",true)
    key(K.KeyboardNormalAttackKeyUp,"fire",false)
    view("StartButton"):AddCursorEventListener(Enum.CursorEventType.CursorClick,function()
        if state.phase=="paused" then
            Game.input(state,"pause",true)
        else
            if state.phase=="victory" or state.phase=="defeat" then Game.input(state,"restart",true) end
            Game.input(state,"start",true)
        end
        return true
    end)
    cursor("PauseButton",Enum.CursorEventType.CursorClick,"pause",true)
    cursor("RestartButton",Enum.CursorEventType.CursorClick,"restart",true)
    for _,element in ipairs(Combat.elements) do
        local prefix="Element_"..element
        cursor(prefix.."Button",Enum.CursorEventType.CursorClick,"select_"..element,true)
        show(prefix.."TouchWell",mobile)
        show(prefix.."TouchEdge",mobile)
        if mobile then
            local icon,button=view(prefix.."Icon"),view(prefix.."Button")
            local function release() icon:SetSizeDelta(48,48);return true end
            button:AddCursorEventListener(Enum.CursorEventType.CursorDown,function()
                icon:SetSizeDelta(42,42)
                return true
            end)
            button:AddCursorEventListener(Enum.CursorEventType.CursorUp,release)
            button:AddCursorEventListener(Enum.CursorEventType.CursorExit,release)
        end
    end
    hold("FireButton","fire")
    hold("LeftButton","left")
    hold("RightButton","right")
    hold("UpButton","up")
    hold("DownButton","down")
    render()
    script:EnableUpdate(true)
end

function OnUpdate(dt)
    Game.step(state,dt)
    render()
end
