# P09 独立评审 · 名字织谱

评审任务 `/root/practice_review`，项目 `20261201-7ef6eccb27-P09`，未参与实现。评审 V1 源码快照 `855ea7b1e73f3cdf3a94ca92a8e0edbc931e0246`，对照批次 discovery 的名字编码、周期接缝、织机序列和可重开视觉交付。CPython 3.12.14、Linux x86_64、Inkscape 1.4，2026-12-02 UTC。

**暂定判定**　结构计算、典型导出和重开通过，合法输入可截断作品标题，需要修正并重绘复验。物理上机效果无实测。

## 验收与实测

- 在产品目录执行 `PYTHONDONTWRITEBYTECODE=1 python verify.py`，退出 0。原验证覆盖 1,364 个综序环、510 个二值环、平纹/斜纹/未约束经纱和两个 SVG 输出的重开。
- 独立以 `examples/reed.json` 为底修改 `phrase="AAAA", groups=["A","B","C","D"], treadling=[1,2,3,4,1,1], repeats=3`，执行 `python warp.py build RECIPE OUT`。修补后 `[1,2]` 重复四次，最后一插是缝口。逐线实际展开三期，取中期浮线的转折起点和延伸距离，核对两面及经纬。普通缝口记录加上恒定无穷浮线共有 12 条标记为跨缝，逐线与导出 ledger 相同。通过 `python warp.py reopen OUT/plate.svg RECOVERED` 获得 4 个逐字节一致文件，对同一非空目录重开则拒绝，已有输出无改写。
- 实际查看了原图 `evidence/bracken.png` 和 `evidence/reed.png`。Bracken 的青橙小交叉重复、Reed 的紫色斜向变化均明显，版头与图例加载，Reed 的四个汉字完整。两份作品在 400 px 样例图均有清楚的轮廓和标题。网格是课堂用的结构示意，观察沿缝或系综仍要找附属说明。

## 待修问题与深化

**P09-01，中等，`warp.py:plate`。** 允许 64 字符，标题字号只按字符数量估算，忽略具体字宽。64 个 W 经真实 Inkscape 以 800×830 渲染，末尾在右画边被切断。对同 SVG 执行 `--query-all`，标题 `text3` 的包围盒 x=40.0839、宽 1130.48，超过版面 x=800 和右边距 x=760。SVG 中的完整文字及重开配方仍在，打印主作品却不能完整传达自定义短语。独立渲染图为 `/tmp/atlas-practice-05510/long-title.png`。负责人 `/root/p09`，修正与复验待补。用可控的宽度布局、分行或确定的尺寸约束，使长拉丁宽字、连续汉字及混合名称在常见查看器均不裁切。

```sh
dir=$(mktemp -d)
name=$(python -c 'print("W"*64)')
python warp.py name "$name" "$dir/long"
inkscape "$dir/long/plate.svg" -w 800 -o "$dir/long.png"
inkscape "$dir/long/plate.svg" --query-all
python warp.py reopen "$dir/long/plate.svg" "$dir/reopened"
diff -r "$dir/long" "$dir/reopened"
```

Handweaving Academy 展示了缝口坏位及创作性修改，Schacht 明确线程、系结、踩踏呈 L 形排布，WeaveDraft 把完整织谱和最长浮线并列。当前图版是有辨识度的起样，loom work order 信息存在不同文件中。深化时以同一重复单元输出带原始位置号的线程、系结、脚序 L 形图，添加两面跨缝和无限浮线的可打印局部证据，在已有两件作品及一个跨缝反例逐格核对。这样能从图上定位重新调整过的端部，并保留结构核验能力。 [Handweaving Academy](https://handweavingacademy.com/how-do-you-create-a-namedraft/) · [Schacht draft guide](https://schachtspindle.com/blogs/faqs/what-is-a-weaving-draft-and-how-do-i-use-it) · [WeaveDraft](https://weavedraft.app/weaving-drawdown/)
