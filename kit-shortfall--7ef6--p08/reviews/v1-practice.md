# P08 独立评审 · 配料缺口台

评审任务 `/root/practice_review`，项目 `20261201-7ef6eccb27-P08`，未参与实现。评审 V1 源码快照 `974b65ccf6c8fa0cb21f66c2400716c6a72a5076`，对照批次 discovery 的最大完整套数、物理拣件与下一套证书验收。CPython 3.12.14，Linux x86_64，2026-12-02 UTC。

**暂定判定**　V1 注册的算法与普通验收在声明范围内通过。拣件、审计和反例校验均实际执行。请用可复验的库存响应改进补齐深化轮，实际作坊输入的易用性仍需验证。

## 验收与实测

- 产品目录的 `PYTHONDONTWRITEBYTECODE=1 python verify.py` 退出 0，含 576 个独立分派小例、样例 2 套/5 个拣件行/下一规模差 3 件、零和极大库存、损坏证书及非法输入。
- 从 `-` 标准输入生成结果并导出后，用 `python audit.py SNAPSHOT PLAN` 重开审计。用种子 8152 产生 36 个三至六行的实例，5 个 SKU，3 个仓位，每种每位库存为 0–6。独立对每个非空要求行子集枚举，取「其 SKU 并集库存除以其每套需求」向下取整的最小值，全部与 `complete_kits` 相同。首尾两份输出均经独立证书程序以 0 退出。将证书的 `deficit` 增 1 后以 2 退出，报 `wrong deficit`。
- 算法正确性由整数流和需求容量共同支持。下一规模的部分流与割容量相等，证书还核验每个 SKU 守恒与实体拣件位置。先前录用的部分流可随残量网络重分配。实际项目样例是合成的平坦 BOM，未声明真实库存或库存预留。独立审计共享输入解析器，流证书本身无需重算优化器。

## 深化问题

**P08-01，中等实用差距，输出的 `next_kit_shortage`。** 该字段给可验证的总缺口和批准库存集。若同一最小割合并了多个采购方向，用户仍需自己判断如何补。下面的 X/Y 互不替代，两者现在各 1 个，报告缺 2。补两个 X 仍只能配一套，按一 X 一 Y 则两套。README 已声明要符合各行批准数，故此项是可复现的行动差距，当前最大流与割结论仍成立。负责人 `/root/p08`，深化和复验待补。让用户为批准的 SKU 输入可补货上限、可选成本或整数单位；求下一套的最小成本补货及完整新拣件单，验证补货后可完成，预算不足则给可重用证书。可先实现等成本的确定性可行建议，再用独立枚举检验成本排序。此改进沿用库存流程，无需采购或预留操作。

```sh
python - <<'PY'
import json, subprocess, sys
requirements = [
    {"line":"A","per_kit":1,"approved":["X"]},
    {"line":"B","per_kit":1,"approved":["Y"]}
]
for x, y in ((1,1), (3,1), (2,2)):
    stock = [{"bin":"Bin","sku":sku,"available":n}
             for sku,n in (("X",x),("Y",y))]
    run = subprocess.run([sys.executable,"kit.py","-"], capture_output=True, text=True,
                         input=json.dumps(dict(requirements=requirements,stock=stock)), check=True)
    result = json.loads(run.stdout)
    print(x, y, result["complete_kits"], result["next_kit_shortage"]["deficit"])
PY
```

复核 InvenTree 通过 BOM 批准替代料及按实体库存分配、KiCost 的数量采购比较及 KiBoM 的变体导出说明。它们支持用户确实要跨批准替代与库存记录做决策；项目已实现独立审计的离线假设场景，缺口数据仍可更贴近下一步动作。没有从参考文档外推其完整功能集合。 [InvenTree Allocation](https://docs.inventree.org/en/stable/manufacturing/allocate/) · [KiCost](https://github.com/hildogjr/KiCost) · [KiBoM](https://github.com/SchrodingersGat/KiBoM)
