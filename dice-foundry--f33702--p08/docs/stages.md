# 制作与验证记录

## V0 · 先验证计数和搜索

用两个不等面数骰检查胜、和、负，用 Schaefer–Schweig 的三骰循环检查三个方向，再用单节点预算与全同标签区分停止原因。首次执行因核心模块尚未实现而失败。实现逐面对比较、多重集去重回溯、已封闭边剪枝后执行 `python -m unittest -v`，3 项通过。尚无可供试玩的实体输出。

## V1 · 从库存走到桌面

实现 `solve` 与 `open`、整组库存检查、面位级 CSV、A4 展开图、单一 PDF；六面骰以外使用带编号的等大签片。新加入的文件往返试验最初因缺少 CLI 失败，随后执行 `python -m unittest -v`，4 项通过。运行 `python press.py solve examples/three-cubes.json proof/table-kit` 得到 37132 次试放、36653 次剪枝；三条目标原始胜率依次为 5/9、5/9、19/36。重开后 PDF 与三张 CSV 字节相同。运行 `python benchmarks.py` 单独核过三个公开项目的 16 个指定方向。

`pdfinfo proof/table-kit/table-kit.pdf` 得到 3 页、595.276 × 841.89 pt、PDF 1.4。用 `pdftoppm -f 1 -l 1 -scale-to 820 -png -singlefile proof/table-kit/table-kit.pdf /tmp/dice-check` 生成并查看第一页渲染，裁切线、折线、六个面、对阵表及校准线在页面内。V1 未做三维接缝拓扑测试，也未做实物掷骰。
