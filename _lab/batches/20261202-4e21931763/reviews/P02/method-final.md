# P02 方法终审 · 通过

独立评审 /root/science_method 于 2026-12-03 UTC 用 `git archive 4fac197b3d08d89d377e3b2ca9cff7f30828c7c7:monotone-page--4e21931763--p02` 取得冻结版本，使用 Linux x86_64、CPython 3.12.14 标准库。原始 2,040 个预设状态与策略组合，以及包含未赋值状态的全部两单元合法表重新通过原独立检查。

V1 保留的归因限制已由受限编码器检验。该编码器先只留下翻转数最低的候选，再最大化受限未来期望。重复相同请求、失败即停、请求均匀变更在各策略间完全相同。四位例的受限最优、无约束最优精确期望分别为 29/16、35/16；首个请求 1 若多翻一位，条件剩余期望从 0 提至 3/4，初态收益 3/8。CLI 对同一串 1,0,1 分别接受 1、3 次。三位对照仅从同成本的候选打破并列获益，初态 3/2、15/8、15/8。[原意见](method.md) · [回归、证书与两条回放](method-final/regression.txt)

独立检查器用精确分数递归，对从空页读 0 的三位满射表逐符号枚举所有写法，得到指定 1,932 张全赋义三元表中，192 张可优化平局，0 张须多翻位。在额外允许未赋值状态时，12,138 张三元表和 2,059 张二元表中，多翻位增益均为零。一般性的三位界仍由支配关系给出：多翻位动作若尚有后继，也只剩一位可置，唯一严格后继为全一状态；当下表示同一消息的任意最少翻位状态也能到达该状态。此论证与四位必要例各自成立。[独立普查](method-final/census_check.py) · [精确输出](method-final/census-output.txt)

在冻结项目根运行下列命令，`R` 为本评审的 P02 目录绝对路径。

```sh
python -B "$R/method/check.py" .
python -B verify.py
python -B wom.py diagnose examples/extra4.json
python -B wom.py replay examples/extra4.json 1 0 1 --policy minflip-expect
python -B wom.py replay examples/extra4.json 1 0 1 --policy expect
python -B "$R/method-final/census_check.py" .
```

限定结论涉及固定解码、理想单调写入与给定请求分布，构造例不提供真实设备上此现象的频率。
