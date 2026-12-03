# P07 同引辨名室 · V4 复验结果

批次 20261202-513aa26c7a，评审人 /root/practical。冻结提交 `92043e2f0722b4494732ba90c3c2c8067f4d0919`。从 Git 单独导出；环境为 Linux x86_64、Python 3.12.14、Pandoc 3.1.11.1 内置 citeproc。上次未通过报告仍保存在 independent-final.md。

## 前次缺陷已关闭

原三作者两篇书目的第二作者为 Jane Meer 和 Jan van Meer。直接运行原探针后，editor 样式均正确展开全名，轮次依次为增加作者、显示首字母、显示全名，字段路径包含第二作者的 non-dropping-particle。把粒子改为 dropping 后，两种样式的四个逐条对照全部吻合。首轮的 J/J.、长作者表前缀反例继续通过。重跑 19 项测试全部通过，包括 V3 既有的 544 个参照标签、V4 新增的 288 个作者位置标签；V4 SHA256SUMS 校验通过。已测范围内没有发现 V4 对 V1–V3 功能的回退。

## 仍有三篇互相碰撞时的误报

在独立书目中取同年的三篇作品。a 的作者为 Hong Lee、Jim Roy、Jan van Meer；b 为 Hong Lee、John Roy、Jan van Meer；c 为 Hong Lee、Jim Roy、Judy Meer、Mina Park。van 录为 dropping-particle。使用实际 CLI、导出并用 show 重开，再将相同 CSL-JSON 和原始 Markdown 引文直接交给 Pandoc 及发布的 editor.csl。a 在 CLI 以「Jan van Meer 2020」结尾，而 Pandoc 只显示「Meer 2020」；c 在 CLI 以「Judy Meer, et al. 2020」结尾，Pandoc 只显示「Meer, et al. 2020」。b 的标签一致。库和引用逆序时差异相同，四个输入条件的 suffix 样式均吻合。

选择中去掉 b 后，a、c 都应显示第三作者全名，两端渲染一致。选择保留三篇且将 c 的第三作者改为 Judy Lane 时，修改后的三条也一致；但 compare 误报未编辑的 a 随着 c 的修改发生标签变化。按 Pandoc，a 修改前后均为「Lee, Jim Roy, Meer 2020」。同一探针在上一冻结点 `681795f9e58c2b7cd44c601f3e2ea45cee82dbf9` 和 V4 的输出完全一致，证明该缺陷在 V4 之前已存在。

**V4 原修复验收通过，项目整体终审仍未通过。** 复验标准包括两种样式、全集/子集与两个顺序，要求最终标签与外部基准一致，并在修订影响中准确报告 a 的前后状态。本次检验限定于所附 en-US 实验样式、单条引文在同一文档中的合成书目。未在其他 CSL 处理器或出版生产环境实测。

在冻结项目根目录运行：

```sh
python3 -B reviews/probe-practical.py
python3 -B reviews/probe-final-practical.py
python3 -B -m unittest discover -s tests -v
sha256sum -c evidence/v4/SHA256SUMS
python3 -B reviews/probe-v4-practical.py
```

[原反例及 19 项回归输出](baseline-v4-practical.txt) · [三篇书目探针及 Pandoc 命令](probe-v4-practical.py) · [相同输入的 V3 输出](probe-v4-before-practical.txt) · [V4 输出](probe-v4-after-practical.txt)
