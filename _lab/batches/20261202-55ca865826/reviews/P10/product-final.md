# P10 V3 产品与视觉终审

独立产品与视觉复验 /root/visual_review，未参与实现。用 git rev-parse 3c367113f9ece4aee7a1906ef415887fce2ab450:packet-witness--55ca86--p10 核对源码树为 `b9dffee3c95940257d49d843d6e163868755ac11`，再以 git archive 解到私有临时目录。Linux、Python 3.12.14、Playwright 和 Chromium 156.0.8078.79。浏览器回放从回环 HTTP 正常入口操作；运行命令为 `python /tmp/visual-final-dec3/review.py P10`，退出码 0。初验见 [产品记录](product.md) 与 [截图盲审](visual.md)。

**结论**　支持 V3 的三案网页推理和六页数字案卷验收。V1 所列的两项缺陷均已闭合。

在归档网页打开原两案，分别尝试空表、漏选仍可成立的折史、引用 Z、选错终判和漏填顶层。两案均解释相应缺项或物证矛盾。完成后分别得到 LR/R− 和 D/E−，打开相反折史能读出对应的展开步骤与顶层。刷新保留已签结果。重调查岬角，勾 D、选 F，再点高亮的本案标签，实测字段仍为 true 和 F。

通过 Node 复制 cases、枚举 harbour 三孔的全部 6 种排列和 compass 两孔的全部 2 种排列，再调用 judge。结果分别恒为 LR、RL 和 D；独立把一枚孔的 y 加 1 mm，两案相容集均为空。这保留了对实质证物改变的辨识。

从首页第三案链接进入双缝纸锁，逐项切换两种折翼次序和两种穿带方向。LRE、LRW、RLE、RLW 的所见依次为圆、三角、三角、圆，展开的 x 坐标分别是 120、130、20、30。第一轮先提交 LRW，被指出与 K 冲突；提交 LRE 和 RLW 才获启封。第二轮 LRE 得到箭尖与 T 冲突的反馈，RLW 结案并能在刷新后恢复。下载的案卷实为 6 页 A4。另从归档复跑 `python evidence/printcheck.py` 与 `node evidence/lock-check.js`，锁带与缝的余量为 2 mm，窗侧纸边为 2 mm。

实际打开 demo/V3 的 desktop、touch、lock-desktop、lock-touch、print-spread 图。第三案把带窗、虚线背段、锁带方向和随输入改变的坐标并列；手机正文重复写出墨记与位置。手机原案的毫米图尺字仍小，图下坐标文字可供查证。纸本第 5–6 页新增裁切模板、观察矩阵与对照答案，较初版的镜射题更接近 Letterlocking 档案中“折后另加固定结构”的研究过程。薄纸数字几何可验，纸带实际穿过多层的松紧、对光精度与耐用性未实测。

<details><summary>独立浏览器原始回显</summary>

```text
P10 156.0.8078.79
harbour empty 请先勾选至少一种折史。
partial 另有折史也与已开物证相容。请交换折序或折轴再检验。
wrong source 请引用本轮刚打开的实测物证。
conflict 物证 A 记录 R−，该折法得到 L−。重新检验被选折史。
wrong face 折史已相容。检查被翻起纸片的正背及孔位所落的分区。
finished 结案：仅「先左翼，再右翼」相容，孔位顶层 R−。
reconstruction ['孔位层次（底→顶）：M+ / R− / L−', '撤销 L 折 · 2 处可见孔', '撤销 R 折 · 3 处可见孔']
compass empty 请先勾选至少一种折史。
partial 另有折史也与已开物证相容。请交换折序或折轴再检验。
wrong source 请引用本轮刚打开的实测物证。
conflict 物证 P 记录 (31, 61) · (61, 31)，该折法得到 (19, 49) · (31, 61)。重新检验被选折史。
wrong face 折史已相容。检查被翻起纸片的正背及孔位所落的分区。
finished 结案：仅「东北角沿 ↘ 折入」相容，孔位顶层 E−。
reconstruction ['孔位层次（底→顶）：S+ / W−', '撤销 U 折 · 2 处可见孔']
reopen 结案：仅「东北角沿 ↘ 折入」相容，孔位顶层 E−。
active case after harmless click True F
LRE 窗心 x=80，最上层 R−。展开对应原纸 (120, 33) mm，开窗可读 ○。
LRW 窗心 x=70，最上层 R−。展开对应原纸 (130, 33) mm，开窗可读 △。
RLE 窗心 x=80，最上层 L−。展开对应原纸 (20, 33) mm，开窗可读 △。
RLW 窗心 x=70，最上层 L−。展开对应原纸 (30, 33) mm，开窗可读 ○。
bad 先左后右 · 朝西与物证 K 冲突：会露出三角印 △。
second bad 先左后右 · 朝东与物证 T 冲突：箭尖会落到东缝外。
winner 结案。先右后左，再从东向西穿带；孔窗中露出左翼背面的圆印，箭尖停在西缝外。
```

</details>
