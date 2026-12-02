# V3 独立复验 · 遗漏的分支

**通过。** 给定候选分支，`cover` 返回可进入它的值，或一组共同覆盖它的旧行。后者每一行都带有具体输入，删掉该行就会留下这个缺口。将该输入交给原规则的 `replay`，可以另行核对实际首次命中行。

2026-12-02 UTC，复验人 `/root/verify_games_final`。冻结提交 `5ccd14828bbcead77d73375ce7daf53fe39309ca`，项目 Git 树 `614d5e1458f4d028a931bce7db3b2d9d4fe64339`。V1 版本与基线实验见[初评](review.md)。本轮按实现人冻结的文件字节验收，SHA-256 如下。

```text
76065b50206fc78b1568fcf5879a69c56eac70752651c2771712963c9a17b0a1  matchspec.py
665118bca525f29605acaed77be106f5d5d95ccc7520f08b3bea1f2c65f122d5  uncover.py
```

## 从候选行到可重放证据

1. 查询随附联合覆盖示例第 5 行，得到成员 2、3，工作量 42。行 2 的专属样本是 `["()","Off","Off"]`，原规则实际首先进入行 1；行 3 的 `["()","On","Off"]` 实际首先进入行 3。移除任一成员，相应样本便无法被剩下成员接住。预算从 1 到 41 均报告未决；直接用预算 1 运行 CLI 返回 3，结果没有成员清单。[冻结示例](../examples/joint-cover.json) · [证书](../evidence/joint-cover-v3.json)
2. 向 `dispatch.json` 重放 `["()","Off","None"]`。前三行均未命中；第一行的分歧位置为 `[1]`（预期 On，实际 Off），第二行为 `[2]`（预期 Some，实际 None）。另建嵌套输入：第一行只接 `["()","L",["Some","L"]]`，第二行兜底。重放 `["()","L",["Some","R"]]`，分歧精确指向 `[2,1]`，首次命中第 2 行。[随附解释输出](../evidence/replay-explained-v2.json)
3. 从项目目录重跑三套随附验证。6 值域的 4,369 个矩阵、19 值域的 300 个嵌套矩阵与枚举一致。52 值域的 548 行分别产生 198 个可达和 350 个覆盖结论。72 个二值分量的例子由两半覆盖，两个见证都可重放，730 个工作单位完成。[覆盖验算](../evidence/cover-verification-v3.txt)

## 独立新矩阵

另用 Python 标准库生成 25 个规则文件。`Color` 有 Ash、Bay、Cinnabar 三值，`Token` 有 Quiet 或 Pair(L/R, L/R) 五值，输入为两者的有序对。独立谓词逐个枚举 15 个具体值，把每一行转成值的集合。通过 CLI 逐行查询并重新解析 JSON，拿集合差校验可达见证，拿集合并集和逐成员删除校验覆盖证书。没有导入项目模块。

首个矩阵专门检验「每行都必要」的含义。第 1 行接 Ash/Quiet，第 2 至 4 行按三个颜色分别兜底，第 5、6 行均全匹配。查询第 6 行，返回第 2、3、4 行。各删一行都会漏掉相应颜色，而单独选第 5 行也是另一组有效证书。Ash/Quiet 在返回组中属于第 2 行，在原始顺序下命中第 1 行。

其余 24 个矩阵用 `random.Random(120213)` 生成，每个先用 `randint(3,8)` 选行数，再等概率选具体值；从根开始，每个节点以 0.23 概率改成通配符，保留节点时按原顺序递归处理子节点。共审查 135 行，77 个可达、58 个覆盖。全部 62 个专属见证经 CLI 重放与逐值枚举一致，其中 4 个的原始首次命中行与所属覆盖成员不同。

## 重现

```sh
sha256sum matchspec.py uncover.py
python3 -B uncover.py cover examples/joint-cover.json 5
python3 -B uncover.py replay examples/joint-cover.json '["()","Off","Off"]' --explain
python3 -B uncover.py cover examples/joint-cover.json 5 --budget 1
python3 -B verify.py
python3 -B verify_review.py
python3 -B verify_cover.py
```

测试范围为声明的无环有限类型及可构造模式。上述工作单位计量符号查询，实际用时还取决于矩阵宽度与行数。
