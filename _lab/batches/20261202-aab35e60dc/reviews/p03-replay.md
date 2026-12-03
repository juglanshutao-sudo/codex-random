# P03 第三名独立评审 · 删去一条资格后的基数与改派成本

评审角色为 r_replay，所审对象为冻结 V1 897d43fa0fc783837e68f9b4903cec2df1f5daaf，职责为独立复算及反例，未参与被审产品编写。[冻结源码和数据](https://github.com/juglanshutao-sudo/codex-random/tree/897d43fa0fc783837e68f9b4903cec2df1f5daaf/matching-sensitivity--aab35e--p03)

## 两套独立算法

在 V8 重新实现整数种子 MT19937 的 Python 洗牌、链距离排序及组块优先排序，再按归档的加边数取前缀。每次删边使用 Hungarian 二分指派。每名员工可指向免费虚位。一条有效指派收益为人数加一，保留原指派再加一；因此首先最大化基数，再最大化保留条数。288 组、14,352 次删除，将每个设置的关键边数、可修复数、最少改派总和及最大值与归档比对，0 行差异。12×12 的 12% 点，随机/链/分块跨八种子分别有 59/26/24 条关键边，37/70/72 条可修复指派，累计成本 112/140/152。12×10 对应关键边 29/16/21。

第二套独立 Python 校验按员工、岗位掩码做动态规划，直接最大化 (匹配基数,保留原边数)，并对作者 Graph.delete 返回的匹配合法性、覆盖大小和覆盖完整性作断言。脚本由此评审提供，批次负责人在独立 Ubuntu runner 执行，本评审已回读 job 的原始 JSON 和退出码 0。36 个未用训练样例的随机图逐删 531 边（5×7 为 191，7×5 为 154，6×6 为 186）。原“物流晚班”的三条边结果为 (0,0)→6岗/成本3，(3,3)→6岗/成本2，(5,5)→5岗/成本 null。[Ubuntu 原始日志](https://github.com/juglanshutao-sudo/codex-random/actions/runs/47097915396/job/144223704456) · [Python 脚本 Git 对象](https://api.github.com/repos/juglanshutao-sudo/codex-random/git/blobs/6ad120c93ee1cb01abeafa680d52f43ca9400abe)

## 极端操作和反例

64×64 图只允许对角和循环后继，取全对角基准。取消一条对角边后，最大基数仍为 64，64 条原指派全部退出，交替路径含 127 条边。CPU runner 实际通过该断言。进一步在左右两侧各留一个孤点，用 3×3 的两边 (0,0),(1,0) 开始。加入 (1,1)，基数由 1 升至 2，关键集由空变为两条对角边。再加 (0,1)，基数保持 2，关键集回到空。后两图都没有饱和任一侧。让基数保持相同是关键集单调包含的充分条件。饱和任一侧只是一种能保证后续基数固定的易查条件。

**研究判定：在声明范围内获得支持。** V2 可并列显示同一非饱和序列的基数与关键集，并允许读者重放长环或更换基准。可审验目标为基数分别 1、2、2，关键边数 0、2、0 以及 64 环最小改派数 64。单边撤销语义下失去基数时保留成本字段 null。

## 可重跑证据

独立 JavaScript 复算器由本评审运行于共享 V8。在仓库根执行 `node replay-oracles.mjs P03` 可以重放下列数值。使用各项目冻结源码及归档数据，不写产品。[评审程序 Git 对象](https://api.github.com/repos/juglanshutao-sudo/codex-random/git/blobs/87a555bbec49f96ff13b5c65b8e28bce17d5f634)

```json
{
  "rows": 288,
  "deletions": 14352,
  "row_mismatches": 0,
  "at_12pct_count_critical_reroutable_costsum": {
    "12/12/random": [
      8,
      59,
      37,
      112
    ],
    "12/12/chain": [
      8,
      26,
      70,
      140
    ],
    "12/12/block": [
      8,
      24,
      72,
      152
    ],
    "12/10/random": [
      8,
      29,
      51,
      103
    ],
    "12/10/chain": [
      8,
      16,
      64,
      127
    ],
    "12/10/block": [
      8,
      21,
      59,
      115
    ]
  },
  "shift_objective_size_removed": [
    [
      [
        0,
        0
      ],
      6,
      3
    ],
    [
      [
        3,
        3
      ],
      6,
      2
    ],
    [
      [
        5,
        5
      ],
      5,
      1
    ]
  ],
  "ring_size_removed": [
    [
      5,
      [
        5,
        5
      ]
    ],
    [
      64,
      [
        64,
        64
      ]
    ]
  ],
  "both_sides_unsaturated": [
    {
      "rank": 1,
      "critical": []
    },
    {
      "rank": 2,
      "critical": [
        [
          0,
          0
        ],
        [
          1,
          1
        ]
      ]
    },
    {
      "rank": 2,
      "critical": []
    }
  ]
}
```
