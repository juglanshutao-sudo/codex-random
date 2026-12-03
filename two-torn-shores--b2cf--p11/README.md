# 一张纸的两岸

[V3 独立复验与冻结版本](REVIEW.md)

一个可以亲手撕开的三幕渡口故事。天亮时，父亲刚刚松开缆绳。午后，等待的人在长凳上留了一封信。夜里，归船上的人靠窗灯认出了旧岸。选一幕，从原画上边缘朝下撕。船、信、灯最终在哪一边，由这条撕线决定。两张透明画片可分开收藏，也可以在原坐标严丝合缝地重组。

## 体验

在本目录运行以下命令，打开 http://127.0.0.1:8111/ 。页面无需联网，无构建步骤。Python 只用于提供静态文件。

```sh
python -m http.server 8111 --bind 127.0.0.1
```

1. 选择「出发」「失约」或「返航」。直接按住原画上沿并拖至下沿后松手，途中可以绕过物件。一次手势产生一条贯通纸面的裂线。过早松手会保留上一张作品。
2. 键盘可用 Tab 选择「直渡」或「绕行」后按 Enter。「两岸间距」可用方向键、Home、End 调整。合到 0 时原画逐像素恢复。可选 0–999999 的纸纹种子以改变局部纹路。
3. 「重演撕纸」循相同断口再走一遍。从合拢状态重演会打开 65 像素。浏览器的减少动态效果设置会略过动画。
4. 导出 1152 × 736 合装图，或分别下载两个 1000 × 600、保留原纸坐标与透明外部区域的 PNG。「断口工艺」可对照顺纹纸边与初版短纤。JSON 版谱存手势、画面、种子、工艺与间距。将它读回即可重演。同个浏览器会暂存最后一件作品。切换章节会换上新纸，保留多件请先存版谱。

## 原作与机制

三张版画均由本目录的 make_plates.py 从空纸生成。撕纸及其版谱独立于作画程序。朝阳图用三层山影、船身红漆与码头的唯一一条缆绳连接左右。等待图用船棚斜梁框出一大片空水面，凳上信封是最小的焦点。夜航图用灯塔的横向光束、窗中金点和反光引导眼睛返岸。邮戳是为这条虚构航线设计的船形双环，三幕故事、构图、几何素材均为本项目原创。网页运行只读随附的 PNG。

- **手势与纸阻。** 将手势落在 600 个行采样上。在每一行目标横坐标左右 15 像素的带中，用动态规划比较带方向的周期纤维阻力、确定性的颗粒阻力、路径偏移与局部转移代价。每个锚点强制穿过。倒序回溯选中一条自上而下的路径。指针向上回折不会追加锚点。可以选取任意离左右边缘至少 25 像素的位置。
- **闭合与材料。** 每行以裂口 x 界定互补的半开像素区间。两个导出把原始 RGBA 原样复制到各自一侧，反侧留透明。装裱时平移两片，仅在两片之间绘海及只在展示时出现的边缘毛丝。合拢不加毛丝。在作画时同步记录船身、信封或灯塔的可见像素，其后的色层会覆盖先前的物件标记。读法根据两片各自实际持有的物件像素判定。
- **边界。** 这是一种二维撕线近似。急横长拉会由锚点插值主导。没有纸张厚度或破坏力学仿真。全局纸齿与分层画形独立生成。V1 未写工艺字段的旧版谱按初版短纤重印。新谱写入断口工艺，须配套使用本引擎及随附原纸；成品附字调用系统字体，跨系统间可能有字形差别。

## 成画及重演

[出发 · 绕行合装](evidence/v3/departure-bend.png) · [左岸片](evidence/v3/departure-bend-west.png) · [右岸片](evidence/v3/departure-bend-east.png) · [可读入的版谱](evidence/v3/departure-bend.json)

| 场景 | 直渡 | 绕行 |
|---|---|---|
| 出发 | [图](evidence/v3/departure-straight.png) · [谱](evidence/v3/departure-straight.json) | [图](evidence/v3/departure-bend.png) · [谱](evidence/v3/departure-bend.json) |
| 失约 | [图](evidence/v3/missed-straight.png) · [谱](evidence/v3/missed-straight.json) | [图](evidence/v3/missed-bend.png) · [谱](evidence/v3/missed-bend.json) |
| 返航 | [图](evidence/v3/home-straight.png) · [谱](evidence/v3/home-straight.json) | [图](evidence/v3/home-bend.png) · [谱](evidence/v3/home-bend.json) |

## 复验及阶段记录

```sh
python -B evidence/v0/probe.py
node check_tear.js
node check_fibers.js
# 可选：重新生成原作需要 Python、Pillow、NumPy
python -B make_plates.py
# 桌面与触屏操作、真实下载、版谱读回、逐像素比较
python -B exercise.py --out /tmp/two-shores-replay
python -B check_subjects.py --out /tmp/two-shores-subjects
python -B check_finishes.py --out /tmp/two-shores-finishes
```

本次环境为 Python 3.12.14、Pillow 13.0.0、NumPy 2.3.5、Node 24.22.3、Playwright 1.62.0、Chromium 156.0.8078.79。浏览器复验会临时开放一个本机回环端口，优先取 PATH 中的 chromium 或 google-chrome。也可安装 Playwright 配套浏览器。合装图另有文字，精确字节复验在相同浏览器、字体和系统中进行。

**V0** 在画原作前预设了互补、端点和纸纹影响三个条件。85 行的竖直手势在纤维反向后有 75 行改变，最大偏离 5 像素；120 × 85 颗像素恰分两边。原试验及预判保留在 [evidence/v0](evidence/v0)。

**V1** 从试纸扩为三张原画、手势版谱、两种预设、张合、纸纹换版、回放及三种 PNG 导出。机制测试对 3,600,000 像素检查 RGBA 复原、透明互斥、锚点与 15 像素约束，6 组换种子共改变 3,184 行。浏览器对三幕 × 两种手势分别读回版谱，再下载合装并比较同环境 SHA-256，对六组真正下载的左右 PNG 逐像素合成并和源画比较。桌面另走手绘、取消、错误种子、坏版谱、刷新、合拢后重演；小屏通过 Chromium 触摸事件实际完成从纸顶到纸底的一笔。独立盲看辨认了渡船和夜航，另以跨过船腹的折线复现单行判断误报。[内核结果](evidence/kernel.json) · [浏览器结果](evidence/v1/result.json) · [桌面](evidence/v1/desktop-torn.png) · [小屏](evidence/v1/mobile-torn.png) · [参照与设计选择](REFERENCES.md)

**V2 · 物件究竟在哪一岸。** 用与原作同步印出的独立单色遮罩标记整件渡船、信封及塔身可见像素。十一组版谱实测左右 PNG。独审折线把 18,483 个船上像素分成 5,147 与 13,336 两份，船壳 (505,400) 在左、(642,400) 在右。另一笔横跨包围框的 1,061 个像素而避开全部船体，整船仍在右岸。三个场景的整件在左、整件在右和两岸各有部分均与提示相符。合拢图的原画区与源图逐像素相等。[V1 独审](../_lab/batches/20261202-b2cfc3913f/reviews/visual/P11.md) · [反例版谱](evidence/v2/ship-crossing.json) · [修正截图](evidence/v2/crossing-fixed.png) · [逐案结果](evidence/v2/subject-results.json)

**V3 · 撕开的纸心。** 用与裂线寻路相同的局部纸纹斜率，以及手势在暴露点前后六行的切向，决定纸层剥离宽度、毛丝卷向和长度。明亮的纸芯让手机夜景的两个纸边可辨。两侧都在原图之外延展，越合拢，暴露宽度越小。同一撕线保持不动单独更换手势，有 518/599 行的纤维端点变化超过 0.1 像素；单独换种子，有 599/599 行改变。样例毛丝长 1.65–13.15 像素。二维曲线模拟剥离，实际纤维材质或张力没有经过测量。[V1/V3 同手势近看](evidence/v3/grain-comparison.png) · [两工艺与两种纸纹的重印结果](evidence/v3/grain-results.json) · [纤维参数](evidence/v3/fiber-kernel.json)

V3 重跑了三幕各两笔的浏览器下载、读回和逐像素互补检查。旧版返航谱在同一 Chromium 和字体环境下仍逐字节重印 V1 合装 PNG。顺纹纸边及换种子后再次读谱也各自得到相同的 SHA-256。桌面重走了拖撕、错误输入、刷新、合拢与重演，小屏以触摸完成夜航图。作者已打开两种屏宽的截图复核纸边，V3 终审结果见页首链接。[桌面](evidence/v3/desktop-torn.png) · [小屏](evidence/v3/mobile-torn.png) · [六幅结果](evidence/v3/result.json)
