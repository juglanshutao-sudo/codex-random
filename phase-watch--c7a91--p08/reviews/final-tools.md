# 变星观测空档图独立复验

任务 `20261202-c7a91-P08`，复验者 `/root/review_tools`，负责人 `/root/p08`，修订协作者 `/root`。**接受修订版本 `5c4a2797d06dd72e3d29dca5848195681fa02a39`**。同时重放 `c2500fc91488c38dd4bb2838606e8d0f884b344c`，在该版发现下述兼容回归，已在接受版本逐项复验。反例采用对应 Git 对象中的 `extended.py`、`phase_math.py`、`phase_watch.py`。

```sh
python -m unittest discover -s tests -q
python phase_watch.py examples/sesar-1013184.txt --target 'S82 1013184' --basis JD --epoch 2453640.791375469104 --period 0.614318300907 --bands SU,SG,SR,SI,SZ --out "$tmp/survey"
python phase_watch.py examples/sesar-1013184.txt --target 'S82 1013184' --basis JD --epoch 2453640.791375469104 --period 0.614318300907 --bands SU,SG,SR,SI,SZ --plan-one --out "$tmp/plan"
```

两个版本各自的 10 项测试通过。普通运行得到 291 条、5 波段，两版的三个文件均与 `evidence/stripe82` 完全相同。加入 `--plan-one` 后，两版输出逐字节相同，其中五带各自的推荐也与 `evidence/one-visit.json` 逐项一致。

按 [首轮反例](review_tools.md) 构造 EXCEL 格式单条数据，在 JD 历元 2451545、周期 1 日时，正午后 0.5 秒的精确相位为 1/172800，5 秒为 1/17280。给月份插入句点后返回 2，错误指向第 4 行。初次复验 `c2500fc` 时，AAVSO 官方字面样例 `12/31/2007 12:59:59 a.m` 因上午标识没有末尾句点而被拒绝。再次运行相同主程序和完全相同输入，`5c4a279` 正确输出，经独立民用 UT 日期运算核对，精确 JD 为 212065822799/86400。另测 `p.m`、`p.m.`、`pm`、`a.m.` 均得到预期结果。[AAVSO Extended DATE 规范](https://archive.aavso.org/aavso-extended-file-format/)

独立构造 B 带相位 0 和 1/2、V 带单点 3/4、R 带仅上限、I 带无输入。以 JD 2451545.75 为规划起点，B 出两种等价选择：相位 1/4 的下次日期为 2451546.25，相位 3/4 正好在规划起点，两者剩余最大弧都是 1/2。V 建议相位 1/4、日期 2451546.25，剩余 1/2；R 和 I 都输出空选项。复验命令为 `python /tmp/c7-final-tools/independent.py 8`。这些结论依赖给定的线性星历及单次有效探测假设，可观测性仍需按台址判断。
