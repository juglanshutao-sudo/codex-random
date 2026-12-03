# P07 同引辨名室 · V1 独立审查

批次 20261202-513aa26c7a，审查任务 /root/practical，被审提交 `3f215186c8ae5312d52afbd70145a943fbd147af`。从该提交单独导出项目；环境为 Linux x86_64、Python 3.12.14、Pandoc 3.1.11.1（内置 citeproc）。核对 briefs/P07.json、README、lens.py 的 read_name/Rendering/analyze/compare、两个发布的 CSL 文件、原测试与报告。

## 缺陷：自然出现的两类书目无法复现所附 editor 样式

独立从 CLI 导出 JSON，用 show 重开。在另外的 Pandoc 进程按相同选择和所附 CSL 渲染同一原始书目。两项作品标题为 a、b，与声明的排序一致，本对照不需要生成临时排序列。

| 两条 2024 年引文 | 本工具 editor | 同一 CSL 的 Pandoc 输出 |
|---|---|---|
| Cole、Park、Singh 三人；第二篇追加 Wu | 第二篇 Cole, Park, Singh, et al. 2024 | 第二篇 Cole, Park, Singh, Wu 2024 |
| 姓均为 Cole，名分别录作 J 和 J. | Cole 2024a / Cole 2024b | J. Cole 2024a / J. Cole 2024b |

前例在揭示第三位后当前标签已分开，程序停止扩展较长作者表；同一套外部样式在该步列出额外合作者。后例在 read_name 先把 J 与 J. 合并，render 步骤因此无法利用原录入形式。修订第二篇作者表的工作流能标记未编辑的第一篇也变动，但修订前标签以及解释它的依据已经和对照端有差距。这会影响编辑对“新增作者是否出现在正文”或“统一点号是否改变引文”的判断。验收需要两个反例通过原始 JSON → CLI → show，逐项与独立 citeproc 比对；应同时核对行级变化、受波及的未编辑记录和对应的消歧轮次。若坚持先归一化的实验语义，需把原始输入和归一化输入在处理器上的差异单独呈现。

## 通过范围

两个反例中的 suffix 样式都与对照端相同。普通的 Jane/Mia 同姓冲突在 editor、suffix 两种样式下也一致。非法选择返回 2，并给出缺失 ID。作者的 9 项测试全部通过，28 篇序列对照以 aa、ab 收尾。既有用例未覆盖上述两个差异。使用范围为声明的两套单条 author-year 实验样式，未对出版稿、全部 CSL 或文献管理器插件做推断。[CSL 消歧规范](https://docs.citationstyles.org/en/stable/specification.html#disambiguation)

## 复跑与证据

```sh
python3 -B -m unittest discover -s tests -v
python3 -B tests/oracle.py examples/series.json examples/series-cited.json
python3 -B reviews/probe-practical.py
```

[独立输入和 CLI/Pandoc 命令](probe-practical.py) · [两样式逐条实测](probe-practical.txt) · [作者测试及 28 项参照重跑](replay-practical.txt)
