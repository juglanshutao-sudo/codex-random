# P03 独立终验 C

审核人 `/root/research_reproduce`。受审提交 `4c0c6467b4ec9f224993cef62df28582e9a6044a`。Python 3.12.14，所有运行均来自冻结子树的干净临时副本。

**结论。** 注册研究及默认费率的重优化通过复验。V1 的服务代价意见已关闭。受审版本尚有一个小费率导出缺陷。

```sh
project=second-choice--0f263e--p03
scratch=$(mktemp -d)
git -C /workspace/lab-41 archive "4c0c6467:$project" | tar -xC "$scratch"
cd "$scratch"
python -B study.py experiment --out run
python -B audit.py --out audit-run
python -B reprice.py --fees 0,0.1,0.25,0.5,1,2,4 --out prices
python -B study.py fit examples/sales.csv --switch-cost 0.25 > quarter.json
python -B verify.py
python -B verify_extensions.py
python -B verify_reprice.py
python -B reviews/reproduction/probe.py
python -B plot_service.py --dir prices
```

独立重放 1,152 组订货结果，最大成本差 2.13×10⁻¹⁴。V1 平均日节省分别为 0.336883、0.161696，V2 与同一转购率的对照相比节省 0.267717、0.919321。V3 18,928 条定价记录、476 条汇总及两张门槛表和示例 JSON 与发布版本逐字节一致，重绘图一致。三个检验脚本共 15 项通过。

冻结库存时，两种方向的收支平衡费率再现为 0.106851、0.166654。取 0.25，冻结库存分别每日多耗 0.451325、0.080867，重新优化后则分别节省 0.044137 [0.006796, 0.091054]、0.088817 [0.052729, 0.126067]；40 次重复分别有 40 和 23 次改订。示例配置从 (0,8) 调整为 (3,5)。这些结果假定顾客接受替代的概率在所有收费情景中固定。

**新增边界缺陷，可复现。** 将 design.json 复制为 small.json，保留首个 regime，设置 replicates=2、train_slots=50、test_days=5，其他不变。运行 `python -B reprice.py --design small.json --fees 0,1e-13 --out tiny-confirm` 返回 1（IndexError）。前三份表已写出，oracle-frontier.csv 为 0 字节。输入验证允许任意正费率，frontier 却以固定的 1e-12 为最小正区间。这项自定义输入终验未通过。应保留合法正区间，在写出结果前确认有完整的费率区间覆盖。
