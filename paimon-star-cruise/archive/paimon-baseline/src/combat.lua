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
