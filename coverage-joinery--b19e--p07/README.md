# Coverage Joinery

把不同 CI 分片的 LCOV 覆盖记录合成一份可再导入的 tracefile，同时保留每个行、分支和函数计数来自哪份文件的哪一行。构建人员可以追查某个计数，也可以在源版本或分支位置发生碰撞时找到需要重新采集的分片。

## 运行

Python 3.10+，标准库。示例输入已随项目提供，可完全离线运行。在本目录执行：

```sh
python3 joinery.py merge examples/negative.info examples/range.info --out joined
python3 joinery.py explain joined examples/grade.c 8
python3 joinery.py merge joined/merged.info --out reopened
cmp joined/merged.info reopened/merged.info
```

示例中，行 8 的执行次数为 2。分片 negative 没有执行这次条件判断，range 对两个出口各取一次。输入包括 gcovr 1.x 和 2.0 两种导出格式。总计为 10/10 行、6/6 分支、2/2 函数。negative 省略 VER，审计会指出该记录，导出不会给整份文件补上另一分片的版本标签。[计数溯源示例](evidence/explain-line-8.txt) · [可再导入的成品](evidence/v1/merged.info)

```sh
python3 joinery.py merge examples/mismatch.info examples/range.info --out collision
```

此命令预期返回 1。打开 collision/audit.json 的 issues 可以看到源路径、代码行号、两个校验值及输入 tracefile 的具体行号。只有全批通过校验才发布 merged.info。正常合并返回 0，参数、访问输出或读取审计失败返回 2。输出目录须是已有父目录下的新名称，已有结果会被保护。[冲突审计](evidence/rejected/audit.json)

不同 worker 导出不同绝对路径时，可多次指定 `--map /build/worker-a/repo=src`。仅匹配完整路径或以斜杠分隔的目录前缀，较长前缀优先。默认按 SF 的完整字符串定位。输入的原始路径、SHA-256、TN 和源记录位置仍可在 audit.json 的 inputs 与 records 中找到。

## 哪个分片独自覆盖了这行？

```sh
python3 joinery.py impact evidence/impact-bundle
python3 joinery.py impact evidence/impact-bundle --json
```

每个输入一行。lost/hit 分别是去掉这个分片后会丢失的命中点数，以及它自己命中的点数。JSON 的 unique 数组给出具体文件、行、分支或函数。三个真实编译分片中，negative 独自执行第 6 行，range 独自执行第 11 行；repeat 命中 8 行、4 条分支、2 个函数，其命中均有其他分片覆盖。它的运行仍然计入执行次数。此报告只说明这些采集文件中记录的命中，不能推断失败检测等其他测试价值。[分片表](evidence/impact.txt) · [逐点 JSON](evidence/impact.json)

同一输入中的多个 TN 属于同一分片，同函数组中的多个别名属于一个函数。只有正计数才构成命中证据。explain 和 impact 会先核对审计格式、计数合计及其来源引用，再显示结果。损坏或不相容的审计退出 2，诊断写入标准错误。

## 合并约定

- 每个输入应代表互不重复的一组执行。工具将各 TN 折叠为一个 TN:merged。相同文件或硬链接重复传入会被拒绝。复制过的文件和来自同一批运行的不同报告需要调用方辨别。
- 数字 DA 计数按源、行相加。BRDA 以行、块、分支为身份；全为 `-` 时导出 `-`，存在数字时只累加已报告的数字。数字 0 与 `-` 在审计中不同，完全没有报告的身份不会制造观察。对于同一行，两个都上报分支的记录必须提供相同的身份集合。
- 版本与行校验值按提交的原始标识作比较。已知标识彼此不同时整批拒绝；有贡献记录缺少标识时保留其计数和身份缺口。仅在该点所有贡献都提供相同标识时把它写回 LCOV。即使路径和标识吻合，工具仍依赖各分片使用兼容的插桩规则。
- 读入旧式 FN/FNDA（含可选结束行）、2.2 分组式 FNL/FNA、分支表达式和文件 VER。以函数起始位置和别名组对齐，保留别名计数。相同名字绑定多个位置、别名组形状改变、已知结束位置冲突均拒绝。有多别名组，或没有结束行且函数名以数字及逗号开头的源，导出 2.2 记录以避免歧义；其余源导出传统函数记录。
- 检查声明的 LF/LH、BRF/BRH、FNF/FNH，重新计算输出汇总。格式错误会报告该输入的首个失败位置并继续检查其他输入。未支持的记录（如 MC/DC）、无法配对的函数和重复计数均会明确报错。输入为 UTF-8 纯文本，允许 BOM、空行、井号注释。
- 内存与审计大小随输入观察数量增长。重新导入 merged.info 可保持计数，原始来源链保存在与它一起交付的 audit.json 中。拒绝报告内的 sources 是诊断中间结果，其数值不适合作为覆盖报表。

## 验证与复现

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v
python3 tools/verify_capture.py --merged evidence/v1/merged.info
```

重建原始编译器材料需要 GCC、对应 gcov、gcovr 8.6。实测为 Debian GCC/gcov 14.2.0、Python 3.12.14。使用已安装 gcovr 的 Python 执行下列命令。capture 脚本逐个编译干净目录中的 grade.c，并用第三个构建连续运行两组参数，获得独立的累计 gcov 文本。*.raw.info 保留导出器原文，便携输入仅替换 SF 路径。

```sh
python3 tools/capture.py new-capture
python3 joinery.py merge new-capture/negative.info new-capture/range.info --out new-result
python3 tools/verify_capture.py new-capture --merged new-result/merged.info
```

重建第三分片并核对其影响：

```sh
python3 tools/capture.py three --with-repeat
python3 joinery.py merge three/negative.info three/range.info three/repeat.info --out three-result
python3 joinery.py impact three-result --json > three-impact.json
python3 tools/verify_impact.py three three-impact.json
python3 tools/verify_capture.py three --merged three-result/merged.info
```

[立项、参照、工具及迭代记录](NOTES.md) · [原始采集及命令](evidence/capture/) · [逐项独立计数对照](evidence/compared-counts.txt) · [LCOV 1.16 再读取输出](evidence/lcov-summary.txt) · [开源许可](LICENSE)

## 本批次最终验收

版本 V3 的代码、修复项和独立复验记录可按提交追溯。[验收记录](reviews/README.md) · [批次报告](../_lab/batches/20261201-b19e74a3/report.md)
