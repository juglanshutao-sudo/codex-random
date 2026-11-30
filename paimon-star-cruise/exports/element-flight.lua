-- Concatenated with game-core.lua and the client script for the client Lua runtime.
local Combat = {}
Combat.elements = {"pyro","cryo","hydro","electro","anemo","geo","dendro"}
Combat.transformMultipliers = {overload=2.75, superconduct=1.5, electrocharged=2,
    swirl=0.6, burning=0.25, rupture=2, hyperbloom=3, burgeon=3, shatter=3}
Combat.level90Base = 1446.8535
Combat.level90Shield = 1851.0603

function Combat.resistance(target, element, now)
    local res = (target.resistances or {})[element]
    if res == nil then res = target.res or 0.1 end
    if element == "physical" and (target.physicalShredUntil or 0) > now then res = res - 0.4 end
    if res < 0 then return 1 - res / 2 end
    if res < 0.75 then return 1 - res end
    return 1 / (1 + 4 * res)
end

local function levelBase(stats)
    if stats.levelBase then return stats.levelBase end
    assert(stats.level == 90, "Reaction level curve currently supports level 90")
    return Combat.level90Base
end

function Combat.transform(stats, target, reaction, element, now)
    local em = stats.em or 0
    return Combat.transformMultipliers[reaction] * levelBase(stats)
        * (1 + 16 * em / (2000 + em) + (stats.reactionBonus or 0))
        * Combat.resistance(target, element, now)
end

function Combat.shieldHP(stats)
    local em = stats.em or 0
    assert(stats.level == 90 or stats.shieldBase, "Shield curve currently supports level 90")
    return (stats.shieldBase or Combat.level90Shield) * (1 + (40/9) * em / (1400 + em))
end

function Combat.direct(stats, target, element, reaction, critical, now)
    local em = stats.em or 0
    local damage = stats.atk * stats.talent
    local amp = 1
    if reaction then
        if reaction.amp then
            amp = reaction.amp * (1 + 2.78 * em / (1400 + em) + (stats.reactionBonus or 0))
        elseif reaction.add then
            damage = damage + reaction.add * levelBase(stats)
                * (1 + 5 * em / (1200 + em) + (stats.reactionBonus or 0))
        end
    end
    local level = stats.level + 100
    local defense = level / (level + (target.level or 90) + 100)
    return damage * (1 + (stats.bonus or 0)) * (critical and (1 + stats.critDMG) or 1)
        * defense * Combat.resistance(target, element, now) * amp
end

local reactive = {pyro=true, cryo=true, hydro=true, electro=true}
function Combat.canApply(target, element, now)
    target.icd = target.icd or {}
    local seen = target.icd[element]
    if not seen or now - seen.start >= 2.5 then
        target.icd[element] = {start=now, count=1}
        return true
    end
    seen.count = seen.count + 1
    return (seen.count-1)%3 == 0
end

function Combat.setAura(target, aura, units)
    target.aura = aura
    target.gauge = aura and (units or 0.8) or 0
end

function Combat.decay(target, dt)
    if not target.aura then return end
    target.gauge = math.max(0, (target.gauge or 0.8) - 0.8 * dt / 9.5)
    if target.gauge <= 0 then Combat.setAura(target, nil) end
end

local function consume(target, units)
    target.gauge = (target.gauge or 0.8) - units
    if target.gauge <= 0 then Combat.setAura(target, nil) end
end

local function pair(a,b,x,y)
    return (a == x and b == y) or (a == y and b == x)
end

function Combat.apply(target, element, now, fromSpread)
    if element == "geo" and (target.frozenUntil or 0) > now then
        target.frozenUntil = 0
        Combat.setAura(target, nil)
        return {name="shatter",element="physical"}
    end
    if not fromSpread and not Combat.canApply(target, element, now) then return nil end
    if (target.quickenUntil or 0) > now then
        if element == "electro" then return {name="aggravate",element=element,add=1.15} end
        if element == "dendro" then return {name="spread",element=element,add=1.25} end
        if element == "hydro" or element == "pyro" then
            target.quickenUntil = 0
            Combat.setAura(target, "dendro")
        end
    end
    local aura = target.aura
    if element == "anemo" or element == "geo" then
        if reactive[aura] then
            consume(target, 0.5)
            return {name=element == "anemo" and "swirl" or "crystallize",element=aura}
        end
        return nil
    end
    if not aura or aura == element then
        Combat.setAura(target, element)
        return nil
    end
    if pair(aura,element,"pyro","cryo") or pair(aura,element,"pyro","hydro") then
        local melt = pair(aura,element,"pyro","cryo")
        local strong = (melt and element == "pyro") or (not melt and element == "hydro")
        consume(target, strong and 2 or 0.5)
        if melt then target.frozenUntil = 0 end
        return {name=melt and "melt" or "vaporize",element=element,amp=strong and 2 or 1.5}
    end
    if pair(aura,element,"hydro","cryo") then
        target.frozenUntil = now + 2
        Combat.setAura(target, "cryo")
        return {name="freeze",element="cryo"}
    end
    if pair(aura,element,"hydro","electro") then
        Combat.setAura(target, "hydro", 0.4)
        target.chargedAt = now + 1
        return {name="electrocharged",element="electro"}
    end
    if pair(aura,element,"pyro","electro") then
        consume(target, 1)
        return {name="overload",element="pyro"}
    end
    if pair(aura,element,"cryo","electro") then
        consume(target, 1)
        return {name="superconduct",element="cryo"}
    end
    if pair(aura,element,"dendro","hydro") then
        consume(target, element=="hydro" and 0.5 or 2)
        return {name="bloom",element="dendro"}
    end
    if pair(aura,element,"dendro","pyro") then
        Combat.setAura(target, "pyro")
        target.burnUntil, target.burnNext = now + 2, now + 0.25
        return {name="burning",element="pyro"}
    end
    if pair(aura,element,"dendro","electro") then
        Combat.setAura(target, nil)
        target.quickenUntil = now + 8
        return {name="quicken",element="dendro"}
    end
    return nil
end

local Game = {}
Game.config = {width=640,height=600,maxHP=3000,maxDamageNumbers=24,fireInterval=0.22}
local lanes = {320,170,470,320,470,170,320,170,470,320,470,170}
local function bounded(list, item, limit)
    if #list >= limit then table.remove(list, 1) end
    list[#list+1] = item
end
local function log(s, message)
    bounded(s.events, message, 96)
    s.eventSerial = s.eventSerial + 1
end
local function nextId(s)
    s.serial = s.serial + 1
    return s.serial
end
local function near(x,y,other,radius)
    return (other.x-x)^2 + (other.y-y)^2 <= radius^2
end
local function clamp(v, lo, hi) return math.max(lo, math.min(hi,v)) end
function Game.new()
    return {phase="ready",element="pyro",x=320,y=65,hp=3000,kills=0,reactions=0,time=0,
        stats={level=90,atk=1000,talent=0.8,critRate=0.25,critDMG=0.5,em=0,bonus=0},
        spawned=0,spawnTimer=0,cooldown=0,enemies={},bullets={},cores={},shards={},effects={},
        damageNumbers={},shield=0,shieldUntil=0,keys={},lastReaction=0,lastReactionName="",
        lastReactionElement="pyro",events={},eventSerial=0,serial=0,rng=12345,damageFlash=0}
end
local function reset(s)
    local fresh = Game.new()
    for k in pairs(s) do s[k] = nil end
    for k,v in pairs(fresh) do s[k] = v end
end
local function finish(s,phase)
    if s.phase ~= "running" then return end
    s.phase = phase
    s.keys = {}
    log(s,phase == "victory" and "EV_WIN" or "EV_LOSE")
end
function Game.input(s,action,down)
    if down == nil then down = true end
    if action=="fire" or action=="left" or action=="right" or action=="up" or action=="down" then
        s.keys[action] = down and s.phase=="running"
        return
    end
    if not down then return end
    if action=="restart" then reset(s); return end
    if action=="pause" then
        if s.phase=="running" then s.phase="paused";s.keys={}
        elseif s.phase=="paused" then s.phase="running" end
        return
    end
    if (action=="primary" or action=="start") and s.phase=="ready" then
        s.phase="running";log(s,"EV_START");return
    end
    if s.phase~="running" and s.phase~="ready" then return end
    for i,e in ipairs(Combat.elements) do
        if action=="select_"..e then s.element=e;return end
        if s.phase=="running" and (action=="switch" or action=="primary") and s.element==e then
            s.element=Combat.elements[i%#Combat.elements+1];return
        end
    end
end
local function popup(s,e,amount,element,critical,reaction,damageKind)
    bounded(s.damageNumbers,{id=nextId(s),x=e.x,y=e.y,amount=amount,element=element,
        critical=critical or false,reaction=reaction,damageKind=damageKind,age=0,life=0.9},24)
end
local function effect(s,e,kind,element,radius)
    bounded(s.effects,{x=e.x,y=e.y,kind=kind,element=element,radius=radius,age=0,life=0.55},24)
end
local function note(s,e,name,element)
    if s.phase~="running" then return end
    s.reactions=s.reactions+1;s.lastReaction=1.25
    s.lastReactionName=name;s.lastReactionElement=element
    popup(s,e,0,element,false,name)
    log(s,"EV_REACTION "..name)
end
local function hurtPlayer(s,amount,element)
    if s.phase~="running" then return end
    if s.shield>0 then
        local ratio=s.shieldElement==element and 2.5 or 1
        local absorbed=math.min(amount, s.shield*ratio)
        s.shield=math.max(0,s.shield-absorbed/ratio)
        amount=amount-absorbed
    end
    if amount>0 then s.hp=math.max(0,s.hp-amount);s.damageFlash=0.25 end
    if s.hp<=0 then finish(s,"defeat") end
end
local function deal(s,e,amount,element,critical,kind)
    if s.phase~="running" or e.hp<=0 then return end
    e.hp=e.hp-amount
    popup(s,e,amount,element,critical,nil,kind or "direct")
    log(s,"EV_HIT "..element.." "..(kind or "direct").." "..tostring(e.id))
    if e.hp<=0 then s.kills=s.kills+1 end
end
local function mayDamage(e,group,limit,now)
    e.damageWindows=e.damageWindows or {}
    local window=e.damageWindows[group] or {}
    while #window>0 and now-window[1]>=0.5 do table.remove(window,1) end
    e.damageWindows[group]=window
    if #window>=limit then return false end
    window[#window+1]=now
    return true
end
local function transformed(s,e,kind,element,group,limit)
    if e.hp<=0 or s.phase~="running" then return end
    if group and not mayDamage(e,group,limit,s.time) then return end
    deal(s,e,Combat.transform(s.stats,e,kind,element,s.time),element,false,kind)
end
local function splash(s,origin,radius,kind,element,group,limit)
    -- The primary enemy may move during knockback. Center the entire burst on its impact point.
    local x,y=origin.x,origin.y
    for _,e in ipairs(s.enemies) do
        if e.hp>0 and near(x,y,e,radius) then
            transformed(s,e,kind,element,group,limit)
            if kind=="superconduct" then e.physicalShredUntil=s.time+12 end
            if kind=="overload" then e.y=math.min(585,e.y+36) end
        end
    end
end
local function burst(s,core,kind,radius)
    if s.phase~="running" then return end
    effect(s,core,kind,"dendro",radius)
    splash(s,core,radius,kind,"dendro","core",2)
    if near(core.x,core.y,s,radius) then
        hurtPlayer(s,0.05*Combat.transform(s.stats,{res=0},kind,"dendro",s.time),"dendro")
    end
end
local function closest(s,point)
    local winner,best=nil,math.huge
    for _,e in ipairs(s.enemies) do
        local distance=(e.x-point.x)^2+(e.y-point.y)^2
        if e.hp>0 and distance<best then winner,best=e,distance end
    end
    return winner
end
local function convert(s,index,element)
    local c=table.remove(s.cores,index)
    if element=="pyro" then
        note(s,c,"burgeon","dendro");burst(s,c,"burgeon",100)
    else
        note(s,c,"hyperbloom","dendro")
        bounded(s.seekersToAdd,{x=c.x,y=c.y,element="dendro",seeker=true,life=2,target=closest(s,c)},32)
    end
end
local function electric(s,primary)
    transformed(s,primary,"electrocharged","electro")
    for _,other in ipairs(s.enemies) do
        if other~=primary and other.aura=="hydro" and near(primary.x,primary.y,other,150) then
            transformed(s,other,"electrocharged","electro")
        end
    end
end
local resolve
resolve=function(s,e,r)
    if not r or s.phase~="running" then return end
    local kind,element=r.name,r.element
    note(s,e,kind,element)
    local radii={overload=110,superconduct=100,electrocharged=150,swirl=150,burning=45}
    effect(s,e,kind,element,radii[kind] or 40)
    if kind=="overload" or kind=="superconduct" then
        splash(s,e,radii[kind],kind,element,kind,kind=="overload" and 1 or 2)
    elseif kind=="shatter" then transformed(s,e,kind,"physical")
    elseif kind=="electrocharged" then electric(s,e)
    elseif kind=="crystallize" then
        bounded(s.shards,{x=e.x,y=e.y-12,element=element,life=15},8)
    elseif kind=="bloom" then
        if #s.cores>=5 then burst(s,table.remove(s.cores,1),"rupture",100) end
        if s.phase=="running" then s.cores[#s.cores+1]={x=e.x,y=e.y-12,life=6} end
    elseif kind=="swirl" then
        transformed(s,e,"swirl",element,"swirl",2)
        for _,other in ipairs(s.enemies) do
            if other~=e and other.hp>0 and near(e.x,e.y,other,150) then
                if element~="hydro" then transformed(s,other,"swirl",element,"swirl",2) end
                if other.hp>0 then resolve(s,other,Combat.apply(other,element,s.time,true)) end
                if s.phase~="running" then return end
            end
        end
        if element=="pyro" or element=="electro" then
            for i=#s.cores,1,-1 do
                if near(e.x,e.y,s.cores[i],150) then convert(s,i,element) end
                if s.phase~="running" then return end
            end
        end
    end
end
function Game.hit(s,e,element)
    if s.phase~="running" or e.hp<=0 then return end
    s.seekersToAdd=s.seekersToAdd or {}
    local r=Combat.apply(e,element,s.time)
    s.rng=(s.rng*48271.0)%2147483647
    local crit=s.rng/2147483647<s.stats.critRate
    deal(s,e,Combat.direct(s.stats,e,element,r,crit,s.time),element,crit)
    resolve(s,e,r)
end
local function spawn(s)
    s.spawned=s.spawned+1
    local armored=s.spawned%3==0
    local hp=armored and 2000 or 1000
    s.enemies[#s.enemies+1]={id=s.spawned,x=lanes[s.spawned],y=555,kind=armored and "armored" or "scout",
        armored=armored,hp=hp,maxHP=hp,speed=armored and 58 or 78,res=armored and 0.3 or 0.1,level=90,gauge=0}
end
local function updateEnemies(s,dt)
    for _,e in ipairs(s.enemies) do
        if e.hp>0 then
            Combat.decay(e,dt)
            if (e.frozenUntil or 0)<=s.time then e.y=e.y-e.speed*dt end
            if e.chargedAt and s.time>=e.chargedAt then
                e.chargedAt=nil;electric(s,e)
            end
            if e.burnNext and s.time>=e.burnNext and e.burnNext<=e.burnUntil then
                splash(s,e,45,"burning","pyro");e.burnNext=e.burnNext+0.25
            end
            if e.burnUntil and s.time>e.burnUntil+dt then e.burnNext=nil;e.burnUntil=nil end
            if e.hp>0 and (e.y<0 or near(e.x,e.y,s,27)) then
                e.escaped=true;e.hp=0;hurtPlayer(s,1000,"physical")
            end
            if s.phase~="running" then return end
        end
    end
end
local function fly(s,b,dt)
    if b.seeker then
        b.life=b.life-dt
        if b.life<=0 then return true end
        if not b.target or b.target.hp<=0 then b.target=closest(s,b) end
        if not b.target then return false end
        local dx,dy=b.target.x-b.x,b.target.y-b.y
        local length=math.sqrt(dx*dx+dy*dy)
        if length<=900*dt+8 then
            b.x,b.y=b.target.x,b.target.y
            burst(s,b,"hyperbloom",20);return true
        end
        b.x=b.x+dx/length*900*dt;b.y=b.y+dy/length*900*dt
        return false
    end
    b.y=b.y+850*dt
    if b.element=="pyro" or b.element=="electro" then
        for i,c in ipairs(s.cores) do
            if near(b.x,b.y,c,24) then convert(s,i,b.element);return true end
        end
    end
    for _,e in ipairs(s.enemies) do
        if e.hp>0 and near(b.x,b.y,e,27) then Game.hit(s,e,b.element);return true end
    end
    return b.y>640
end
local function agePool(pool,dt)
    for i=#pool,1,-1 do
        local p=pool[i];p.age=p.age+dt
        if p.age>=p.life then table.remove(pool,i) end
    end
end
local function update(s,dt)
    s.time=s.time+dt;s.lastReaction=math.max(0,s.lastReaction-dt)
    s.damageFlash=math.max(0,s.damageFlash-dt)
    if s.shieldUntil<=s.time then s.shield=0 end
    agePool(s.effects,dt);agePool(s.damageNumbers,dt)
    local dx=(s.keys.right and 1 or 0)-(s.keys.left and 1 or 0)
    local dy=(s.keys.up and 1 or 0)-(s.keys.down and 1 or 0)
    local scale=dx~=0 and dy~=0 and 0.70710678 or 1
    s.x=clamp(s.x+dx*320*scale*dt,20,620);s.y=clamp(s.y+dy*320*scale*dt,25,565)
    s.spawnTimer=s.spawnTimer-dt
    if s.spawned<12 and s.spawnTimer<=0 then spawn(s);s.spawnTimer=s.spawnTimer+1.8 end
    s.cooldown=math.max(0,s.cooldown-dt)
    if s.keys.fire and s.cooldown<=0 then
        bounded(s.bullets,{x=s.x,y=s.y+24,element=s.element},32)
        s.cooldown=Game.config.fireInterval
    end
    for i=#s.shards,1,-1 do
        local shard=s.shards[i];shard.y=shard.y-80*dt;shard.life=shard.life-dt
        if near(shard.x,shard.y,s,36) then
            s.shield=Combat.shieldHP(s.stats);s.shieldElement=shard.element;s.shieldUntil=s.time+15
            table.remove(s.shards,i)
        elseif shard.life<=0 or shard.y<0 then table.remove(s.shards,i) end
    end
    for i=#s.cores,1,-1 do
        local c=s.cores[i];c.y=math.max(0,c.y-35*dt);c.life=c.life-dt
        if c.life<=0 then
            table.remove(s.cores,i);burst(s,c,"rupture",100)
            if s.phase~="running" then return end
        end
    end
    updateEnemies(s,dt)
    if s.phase~="running" then return end
    s.seekersToAdd=s.seekersToAdd or {}
    for i=#s.bullets,1,-1 do
        if fly(s,s.bullets[i],dt) then table.remove(s.bullets,i) end
        if s.phase~="running" then return end
    end
    for _,b in ipairs(s.seekersToAdd) do bounded(s.bullets,b,32) end
    s.seekersToAdd={}
    for i=#s.enemies,1,-1 do
        if s.enemies[i].hp<=0 then table.remove(s.enemies,i) end
    end
    if s.spawned==12 and #s.enemies==0 then
        -- Victory requires intercepting all twelve. A surviving missed enemy costs HP
        -- and resolves the round as defeat when the final wave is over.
        finish(s,s.kills==12 and "victory" or "defeat")
    end
end
function Game.step(s,dt)
    if type(dt)~="number" or dt<=0 or dt~=dt or dt==math.huge then return end
    local remaining=dt
    while s.phase=="running" and remaining>0.0000001 do
        local tick=math.min(remaining,1/60)
        update(s,tick)
        remaining=remaining-tick
    end
end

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
