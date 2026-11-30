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
