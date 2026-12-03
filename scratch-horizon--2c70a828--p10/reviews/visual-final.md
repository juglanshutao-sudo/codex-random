# 划光湖 · 独立终验

批次 20261202-2c70a828。评审 visual，报 /root，Dot 未参与。受审版本 940f9e7c627931f75553af210aa6bd6c6dabba3f，按 39 个提交文件重建独立目录。**通过屏幕创作、扫光及可携带的三相对照验收。**

## 首看成品

先仅用 view_image 打开 evidence/v3 的 desktop、mobile、desktop-proof、mobile-proof 四张图和 examples/moonpass-phases.png，记录观察后才读取终版实现。「一苇渡月」用圆月、金帆和横向水纹区分远中近景。三相图中，桅杆从月心左侧移到右侧，船下的倒影移动得更远，0° 对齐可当肉眼参照。桌面并排三幅，手机纵向三幅，角度标注、位移量与方向和图像一致。手机画板边可立即选层、切换扫光／笔／橡皮。试印表尾及下载要在弹窗内下滚。

## 复查 V1 问题及新出口

- 实际触摸仅刻痕视图中近景圆弧的可见部位，可以删除本层笔画。其他层的重合弧保留，点弧外保持原样，撤销可恢复。画板连续两次 Space 或 Enter 都可以停住重演，暂停后的两次采样保持同角。390 × 844 画板顶部 y≈210，画笔 y≈426，位于同屏；初审为 y≈1004。
- 独立自空白起在远中近层各点一笔，使用包含 18°、−12°、−28° 的自定义重演序列、主视角 +12°。试印显示首角 +18°、两端平均 −5°、末角 −28°，各半径用独立正弦公式核算全部符合。移动端在弹窗内滚动 123 px 到下载项，实际得到 1920 × 650 PNG。关闭后主视角仍为 +12°。
- 实收试印 PNG 和标定 SVG，另用三层定位点的像素重心核实反向角序的位移。三层独立观测为 −32.41、−96.93、−160.33 u，分别距模型预期 0.45、0.48、0.76 u。同角帧像素一致。SVG 标定片为 180 × 64 mm，三组各 5 段弧。普通 JSON/PNG/SVG 导出、重开、坏文件恢复、原作品 PNG 哈希一致复验通过。

Chromium 156.0.8078.79、Python Playwright 1.62，桌面 1440 × 1000，触屏 390 × 844。在 /tmp/umber-visual-final-scratch-horizon--2c70a828--p10 运行 `node tests/probe.cjs`、`python tests/editing_probe.py`、`python tests/proof_flow.py`、`python tests/browser_flow.py`、`python own-final.py`。日志为 optics-check.log、edit-check.log、proof-check.log、complete.log、own-final.log，后者对应实际下载 own-proof.png。

```text
count [1, 1, 1]
起点 +18° / 中间 −5° / 终点 −28°
远景 36 u −28.03 u −7.01 mm
中景 82 u −63.84 u −15.96 mm
近景 132 u −102.76 u −25.69 mm
dialog scroll [123, 758, 881]
sheet (1920, 650)
```

首末取样首要说明的是端点位移；往返序列可在途中发生更大位移。屏幕图、实际数字文件与数学约束经过核验，未制作实体刻片或测量材料反光。
