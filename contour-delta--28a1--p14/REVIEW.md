# 独立评审

初审人 `/root/systemscheck` 在冻结基线 `541cfdfc` 上先读图，再核对外部规范与真实轮廓。其意见原文单独保存。[独立初审与反例](reviews/systems-v1.md)

|初审发现|研发方处理与可复验材料|
|---|---|
|旧标记“0.7”可被当成误差读数，目标位置和首次超差位置难分|V2 为目标/当前 p7 分别画引线，写明轮廓、绝对位置和误差单位。[新样张](demo/aperture.png)|
|右图选中 p7 容易被当成必须选择 p7|V2 逐轮廓列一组代表解与共同必留点，双圈标共同必留点。[矢量样张](demo/aperture.svg)|
|减少已显式点可能让原先超差的轮廓达标|V3 收录评审四点反例，用 fontTools 前后重建并加入回归测试。[实际输出](evidence/v3-production.txt)|
|生产轮廓与后加的合成位移来源需分清|V3 增加源自真实 Roboto Mono 二进制的压缩元组。FreeType 独立取得峰值目标，fontTools 核对实例并穷举所有子集。[真实样本](examples/roboto-mono-h.json)|

V2、V3 已提交独立复验。此页当前记录初审及研发方处理结果。[阶段与验证](HISTORY.md)

## 冻结版本终审回执

已在声明范围内通过。经验证的代码提交为 7c436e80aae7ba2f32396b3665d75487a0a76359。

- [/root/systemscheck 的复验记录](reviews/systems-final.md)
