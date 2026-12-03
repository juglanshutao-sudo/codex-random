# 纸窗深处 · 独立终审

20261202-513aa26c7a / P12，评审者 creativeqa。审查提交 `01e33427b9c1a3a925f22a83cfb4b7cdd197c657`，Linux、CPython 3.12.14、Inkscape 1.4，冻结 git archive 副本。**终审通过**，适用于平行格网薄板、零厚度折边与全书同步对称内折的数字诊断。

- **V2 关闭错误装配指令。** 运行 `python -B reviews/probe-v1.py`。15 mm 板宽、60 mm 跨距场景仍可用于分析，装配页已撤去笼统的内折指令，对应段首次接触位置 58.095 mm；9 mm 跨距的正例可正常展开。复验前窗 81 mm²、中心纸岛投影 3.24 mm²、补桥去岛、视点移动和重开全部导出同字节。另运行 `python -B verify.py`，含恰好接触的边界，六项测试通过。
- **V3 三跨在同一开度停下。** `python -B reviews/probe-final.py /tmp/paper-final.svg` 新建板宽 15 mm、连续跨距 9、15、25 mm 的四板书。手算最后一跨首次接触时板距为 20 mm，故整本最小开度 80%。请求 0 或 70% 均止于 80%，全深 39.2 mm，三段侧折中点余隙为 9.6、6.0、0.0 mm；要求全开则深 49 mm。探针实际解析 SVG，两列红圈只定位在接触的 L03–L04 层间。输入开度 1.01 返回 2 且不创建场景。
- 用 Inkscape 渲染并打开上述探针的新折图、港湾原例的正视与装配图。新折图清楚显示 70% 请求与 80% 可达值，末跨红圈与实际中折点重合。绿色胶耳及两列间距标记可辨。未裁纸、粘接或测量实体公差；逐层独立收折方式超出模型。

同目录 independent-final-legacy.txt、independent-final-v3.txt 与 probe-final.py 可核对数值与命令，independent-final-render.png 为新三跨折图的实际渲染。
