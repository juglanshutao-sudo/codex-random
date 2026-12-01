# 迭代记录

|版本|目标与落地|执行与结果|当时缺口|
|---|---|---|---|
|V0|建立单梁接触链，逆序累计上方全部一阶矩；不同宽/质量和配重方向可建模。|先运行 node tests/engine.cjs 得到模块尚未存在，再实现并重跑，输出 lower failure、neutral edge、point contact pass。|未有玩家界面及可解关卡证明。|
|V1|实现三关、种子共享货架、调位及配重、可检查的各层载荷、完整胜负计分、自动保存、可逆逐帧重放和可导出 JSON；双尺寸实机操作。|node tests/engine.cjs，8,961 个接缝和独立双端矩吻合。python3 tests/browser.py --screenshots，桌面键盘、手机触屏均通过，输出在 evidence/verification.txt。|待冻结版本独立复核，尚未在物理手机测量。|
