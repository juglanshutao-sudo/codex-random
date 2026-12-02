# P06 独立评审 · 分段面团称量单

评审任务 `/root/practice_review`，项目 `20261201-7ef6eccb27-P06`，未参与实现。评审 V1 源码快照 `974b65ccf6c8fa0cb21f66c2400716c6a72a5076`，对照批次 discovery 的分段称量与守恒验收。CPython 3.12.14，Linux x86_64，2026-12-02 UTC。

**暂定判定**　分段算术、秤格守恒、文件交接通过。粗秤可能给出可打印却不可按配方配成的酵种，须修正阶段可操作性并复验。

## 验收与实测

- 产品目录的 `PYTHONDONTWRITEBYTECODE=1 python verify.py` 退出 0，含 300 个不变量用例和 80 个地板/天花板 exhaustive 比对。README 对整体绝对行误差的最优性说明与实现相符。
- 独立调用 `python mix_ticket.py examples/country.json --pieces 4 --piece-g 430`，分别以 `--stage preferment`、`--stage final`、`--json` 重定向到三个文件，重开核对。酵种为 400 g，主料 800 g 面粉、500 g 水、20 g 盐，共 1,320 g，主混合页列一次 400 g 酵种转移。八克反例把酵种水合率改为 1100% 后，退出 2 并明确指出可用面粉或水不足，修正酵种水合率后可重跑。
- 数学机理与验收一致：先从总目标反算总面粉，再扣除酵种对应的粉水，最后按余数分配，JSON 保留有理数。原始配方和生产目标是可重开的依据，打印件是输出。在本次使用了合成配方，无真实作坊实秤验证。

## 待修问题与深化

**P06-01，高，`mix_ticket.py:build` 及称量单。** 下面是 8 g 可达总量、1 g 秤格。理想行顺序为 0.4、0.6、3.6、3.4 g，现有分摊输出 0、1、4、3 g，酵种单却打印 `Complete build: 1 g` 并可正常发给下游。总水合率仍等于 100%，掩盖了酵种已退化成清水。警示提示换细秤，使用者若只能用现秤，地板/天花板范围内有 `1,1,3,3` 这一解，四个正目标都保留且总量仍为 8 g，带来 0.4 g 的额外总行误差。负责人 `/root/p06`，修正和复验待补。优先保全有定义的阶段，再在可行行中优化偏差。若没有阶段可行分配，明确拒绝发出票据或等待明确选择降级。实际酵种、整体水合和误差需分别可读。

```sh
f=$(mktemp)
cat > "$f" <<'JSON'
{"name":"Coarse build","flours_pct":{"Flour":100},"water_pct":100,"additions_pct":{},"preferment":{"flour_pct":10,"hydration_pct":150}}
JSON
python mix_ticket.py "$f" --pieces 1 --piece-g 8 --scale-g 1 --stage preferment
python mix_ticket.py "$f" --pieces 1 --piece-g 8 --scale-g 1 --json
```

Sacramento Sourdough 可分辨酵种和主面团组成，CookBank 显式提供 seed:flour:water 构建项。Mix Ticket 已经能从件数开始且记录精确舍入。深化时可增加显式酵头组成抵扣，校验酵头粉水分别不超过构建分配，再用一份能实际称量的打印单核对三段守恒。第二个可测目标是给无法等重分割的批量提供两档秤格件数，并在 JSON 核验每件总和与转移重量。 [King Arthur percentages](https://www.kingarthurbaking.com/pro/reference/bakers-percentage) · [Sacramento Sourdough](https://www.sacramento-sourdough.com/bakers-percentages-calculator/) · [CookBank](https://cookbank.app/bakers-percentage)
