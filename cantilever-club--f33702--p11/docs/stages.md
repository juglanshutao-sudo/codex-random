# 迭代记录

|版本|目标与落地|执行与结果|当时缺口|
|---|---|---|---|
|V0|建立单梁接触链，逆序累计上方全部一阶矩；不同宽/质量和配重方向可建模。|先运行 node tests/engine.cjs 得到模块尚未存在，再实现并重跑，输出 lower failure、neutral edge、point contact pass。|未有玩家界面及可解关卡证明。|
|V1|实现三关、种子共享货架、调位及配重、可检查的各层载荷、完整胜负计分、自动保存、可逆逐帧重放和可导出 JSON；双尺寸实机操作。|node tests/engine.cjs，8,961 个接缝和独立双端矩吻合。python3 tests/browser.py --screenshots，桌面键盘、手机触屏均通过，输出在 evidence/verification.txt。|待冻结版本独立复核，尚未在物理手机测量。|
|V2|根据 /root/p09 的独立盲审和 V1 冻结源码复核，修正投影文字、在图上标出所选接触、给失败使用红色结算并标出失稳位置。以矢量箭头修复缺字；手机三枚横排梁卡令主操作在 390×844 首屏可见。|冻结源 39138be2d68ea2c66fe790f28d33da55c70f6566。新增 Girder −18 cm、配重右的前门回归：候选梁端 −4 cm，整叠仍准确显示 Stack reach 12 cm；点击 J2 改变图上定位。python3 tests/browser.py --screenshots 两种尺寸通过，已打开新图核对。|尚难从一次单向回放看出「只改配重」的影响。|
|V3|把同一手翻转配重的反事实比较加入任一棋谱，并加入下层先翻的可操作例题；原局逐层矩表可下载。补上包含向内退让的第三关示例。|node tests/engine.cjs 验证 J4 零余量仍平衡，J3 右缘矩 −8 kg·cm，翻向恢复稳定。python3 tests/browser.py --screenshots 在桌面和触屏都读出 J3 −0.73 cm、对照成功、恢复原局，且下载原始九行矩表复核。完整输出见 evidence/verification.txt。|已测量默认三关；任意自选种子尚无通关保证。实体手机和真人体验仍未验证。|
