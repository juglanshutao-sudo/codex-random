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
