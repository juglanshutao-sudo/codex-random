-- Genshin formula subset; radius/time adaptations live in game-core.lua.
-- Complex multi-aura priority is scoped, not a native engine clone.
local Combat = {}
Combat.elements={'pyro','cryo','hydro','electro','anemo','geo','dendro'}
Combat.multipliers={overload=2.75,superconduct=1.5,electrocharged=2,swirl=0.6,
  burning=0.25,bloom=2,hyperbloom=3,burgeon=3,shatter=3}
function Combat.resistanceMultiplier(resistance)
  if resistance < 0 then return 1-resistance/2 end
  if resistance < 0.75 then return 1-resistance end
  return 1/(4*resistance+1)
end
function Combat.levelMultiplier(stats)
  assert(stats.level==90 or stats.levelMultiplier~=nil,'Reaction level table only verified at level 90')
  return stats.levelMultiplier or 1446.8535
end
function Combat.resistance(target,element)
  local r=target.resistances and target.resistances[element] or target.resistance or 0.1
  if element=='physical' and (target.physicalShredUntil or 0)>(target.combatTime or 0) then r=r-0.4 end
  return r
end
function Combat.calculate(stats,target,element,reaction,critical)
  local name=type(reaction)=='table' and reaction.name or (reaction==true and 'melt' or reaction)
  local def=(stats.level+100)/((stats.level+100)+(target.level+100)*
    (1-math.min(0.9,stats.defenseReduction or 0))*(1-(stats.defenseIgnore or 0)))
  local res=Combat.resistanceMultiplier(Combat.resistance(target,element)-(stats.resistanceReduction or 0))
  local amplify=1;local em=stats.mastery or 0
  if name=='melt' or name=='vaporize' then
    local forward=(name=='melt' and element=='pyro') or (name=='vaporize' and element=='hydro')
    amplify=(forward and 2 or 1.5)*(1+2.78*em/(em+1400)+(stats.reactionBonus or 0))
  end
  local additive=0
  if name=='aggravate' or name=='spread' then
    additive=(name=='aggravate' and 1.15 or 1.25)*Combat.levelMultiplier(stats)*
      (1+5*em/(1200+em)+(stats.reactionBonus or 0))
  end
  local base=stats.attack*stats.talentMultiplier
  local amount=(base+additive)*(1+stats.damageBonus)*(critical and (1+stats.critDamage) or 1)*def*res*amplify
  return {amount=amount,base=base,additive=additive,defense=def,resistance=res,amplify=amplify,critical=critical}
end
function Combat.transformative(stats,target,element,name)
  local em=stats.mastery or 0
  return (Combat.multipliers[name] or 0)*Combat.levelMultiplier(stats)*
    (1+16*em/(2000+em)+(stats.reactionBonus or 0))*
    Combat.resistanceMultiplier(Combat.resistance(target,element)-(stats.resistanceReduction or 0))
end
function Combat.shieldStrength(stats)
  assert(stats.level==90 or stats.shieldBase~=nil,'Shield level table only verified at level 90')
  local em=stats.mastery or 0
  return (stats.shieldBase or 1851.0603)*(1+(40/9)*em/(1400+em))
end
function Combat.decay(target,dt,now)
  target.combatTime=now or ((target.combatTime or 0)+dt)
  if target.aura then
    target.gauge=math.max(0,(target.gauge or 0)-dt/11.875)
    if target.gauge<=0.0000001 then target.aura=nil;target.gauge=0 end
  end
  if (target.physicalShredUntil or 0)<=target.combatTime then target.physicalShred=0 end
end
local function consume(target,units)
  target.gauge=math.max(0,(target.gauge or 0)-units)
  if target.gauge<=0.0000001 then target.aura=nil;target.gauge=0 end
end
local function attach(target,element)
  if element~='anemo' and element~='geo' then target.aura=element;target.gauge=0.8 end
end
local function pair(a,b,x,y) return (a==x and b==y) or (a==y and b==x) end
-- First two return values preserve the M1 melt/apply API. Third is reaction metadata.
function Combat.apply(target,element,now,spreadApplication)
  target.combatTime=now;target.icd=target.icd or {}
  local group=target.icd[element];local applies=spreadApplication==true
  if not spreadApplication then
    if group==nil or now-group.start>=2.5-0.0000001 then
      group={start=now,hits=1};target.icd[element]=group;applies=true
    else group.hits=group.hits+1;applies=group.hits<=24 and (group.hits-1)%3==0 end
  end
  -- This level's Geo projectiles are blunt; shatter isn't gated by aura ICD.
  if element=='geo' and (target.frozenUntil or 0)>now then
    target.frozenUntil=0;target.aura=nil;target.gauge=0
    return false,applies,{name='shatter',element='physical'}
  end
  if not applies then return false,false,nil end
  if (target.quickenUntil or 0)>now and (element=='hydro' or element=='pyro') then
    attach(target,'dendro');target.quickenUntil=0
  end
  if (target.quickenUntil or 0)>now and (element=='electro' or element=='dendro') then
    attach(target,element)
    return false,true,{name=element=='electro' and 'aggravate' or 'spread',element=element}
  end
  local aura=target.aura
  if aura==nil then attach(target,element);return false,true,nil end
  if aura==element then attach(target,element);return false,true,nil end
  local r={aura=aura,element=element}
  if pair(aura,element,'pyro','cryo') then
    r.name='melt';consume(target,element=='pyro' and 2 or 0.5);target.frozenUntil=0
  elseif pair(aura,element,'pyro','hydro') then
    r.name='vaporize';consume(target,element=='hydro' and 2 or 0.5);target.burningUntil=0
  elseif pair(aura,element,'pyro','electro') then
    r.name='overload';r.element='pyro';consume(target,1)
  elseif pair(aura,element,'cryo','electro') then
    r.name='superconduct';r.element='cryo';consume(target,1)
  elseif pair(aura,element,'cryo','hydro') then
    r.name='freeze';r.element='cryo';attach(target,'cryo')
  elseif pair(aura,element,'hydro','electro') then
    r.name='electrocharged';r.element='electro'
    target.ecHydro=0.8;target.ecElectro=0.8;attach(target,'hydro')
  elseif (element=='anemo' or element=='geo') and
    (aura=='pyro' or aura=='hydro' or aura=='cryo' or aura=='electro') then
    r.name=element=='anemo' and 'swirl' or 'crystallize';r.element=aura
    if element=='geo' and (target.lastCrystal or -100)+1>now then return false,true,nil end
    if element=='geo' then target.lastCrystal=now end
    consume(target,0.5)
  elseif pair(aura,element,'pyro','dendro') then
    r.name='burning';r.element='pyro';attach(target,'pyro');target.quickenUntil=0
  elseif pair(aura,element,'hydro','dendro') then
    r.name='bloom';r.element='dendro';consume(target,element=='hydro' and 0.5 or 2);target.quickenUntil=0
  elseif pair(aura,element,'electro','dendro') then
    r.name='quicken';r.element='dendro';attach(target,'dendro')
  else
    -- Neutral coexistence preserves the first displayed aura in this preview.
    return false,true,nil
  end
  return r.name=='melt',true,r
end
function Combat.rollCritical(state,rate)
  state.rng=(state.rng*16807.0)%2147483647
  return (state.rng-1)/2147483646<rate
end
