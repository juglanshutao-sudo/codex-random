# 派蒙的星海巡航

用户指定派蒙担任玩家角色，把最早的火冰双元素射击关卡扩展到七元素。关卡整体方向来自用户提供的开发简报，关卡武器数值、两类敌方单位、轨道、节奏和二维反应距离是关卡设计。GitHub 上的 Beyond Simulator 和 8itlab 工具用于运行工程和构建候选。

复原基线采用 12 名来袭敌人的短局，支持准备、开始、移动、射击、元素切换、暂停、重开、胜利和失败。玩家可将两种元素按顺序打在同一敌人上，或以火雷引爆水草反应生成的草原核。

| 组合 | 反应与可验证的玩法效果 |
| --- | --- |
| 火冰、水火 | 融化和蒸发按触发方向放大本次命中 |
| 火雷、冰雷 | 超载爆炸击退，超导造成范围伤害并降低物理抗性 |
| 水雷、水冰、钝击冰冻目标 | 感电持续伤害，冻结阻止敌人移动，碎冰造成物理伤害 |
| 风或岩击中火水冰雷附着 | 扩散传播元素，结晶生成可拾取的护盾晶片 |
| 草火、草水 | 燃烧持续伤害，绽放生成草原核 |
| 雷或火命中草原核 | 超绽放产生追踪伤害，烈绽放造成范围草伤 |
| 草雷并继续雷或草 | 原激化建立状态，超激化和蔓激化为触发攻击添加伤害 |

当前玩法采用二维命中判定、有限附着状态、固定状态时长。原神复杂多光环共存、特定角色启用的月反应、多人伤害归属与正式游戏的完整韧性系统均超出本版复原范围。实测覆盖范围和当前数值见源码和 docs/VALIDATION.md。

数值来源：[KQM 剧变反应](https://library.keqingmains.com/combat-mechanics/elemental-effects/transformative-reactions)、[激化反应](https://library.keqingmains.com/combat-mechanics/elemental-effects/additive-reactions)、[元素量](https://library.keqingmains.com/combat-mechanics/elemental-effects/elemental-gauge-theory)、[护盾](https://library.keqingmains.com/combat-mechanics/damage/shields)。
