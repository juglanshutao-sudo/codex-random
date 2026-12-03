# Development record

## V0 · Reproduce the most consequential assumption

Target: establish the kg-to-mg conversion and recover the teaching notebook's discharge from the original dated readings and the independently fitted concentration slope. Before comparing the alternative background and quadrature rules, use the archived notebook's first 150 readings, its strict 190 < t < 700 s mask, right rectangles and 100 kg. A one-decimal result differing from 11.9 m³/s refutes this replay. The CSV footer and the executable notebook agree on mass. See SOURCES.md for the contradictory annotations.

Run `python3 probe.py`. The saved standard output in `evidence/v0.json` records sample count, slope, intercept, R², background, area and discharge. The notebook's own answer is an arithmetic check within the same dataset. A field validation requires an independent measurement. Next stage: auditable two-window integration with timestamp and completeness checks.

## V1 · Close the audit loop

Implemented separate flank anchors, signed trapezoids using physical seconds, independent pretrend-to-tail comparison, explicit tolerances, strict ingest, atomic JSON export and raw-input hashes. Public command checks exercise the original CSV, flat and sloping analytical controls, irregular steps, a raised tail, a truncated real record, gaps, duplicate timestamps and non-finite input. The archived outputs are direct CLI summaries. The real trace yields 11,911.6472 L/s and 590 interval terms; the triangle yields 10 L/s. The raised-tail sample suppresses discharge. For a new audit use the commands in README. Field mixing, mass recovery, non-linear background drift and transferability of the original instrument assumptions remain outside single-point numerical verification.

## V2 · 背景窗边界缺采

独立评审用 21–60 s 的采样缺口复现了 V1 误发流量。使用同一 CSV 与同一配置，在修复前后分别执行公开 CLI。V1 报最长间隔 5 s 并给 34.090909 L/s，V2 报 39 s、后窗内交集 19 s、退出 2 且 Q=null。观测积分段仍然完整，其 8+21+15=44 mg·s/L 仍可查。完整对照 Q=34.090909 L/s。见 `samples/window-edge/`、`evidence/v2/{v1-before,v2-after,v2-full}.json` 以及同目录哈希。复验为 `python3 -B verify.py`。回归还覆盖左侧对称缺采、等于阈值、窗外间隔仅接触边界、后窗完全超出记录。现行算法显式给出两背景窗和名义/实际积分段各自的覆盖证据。V3 将量化原始样本中质量注释、标定解释与选窗对结论的影响。

## V3 · 将原始证据分歧带入现场复算

在 V2 的覆盖审计上增加每条背景实测值、双侧基线残差与前趋势残差，以及可复算的替代参数清单。真实 CSV 的 261 条背景读数和 590 项间隔可由单个原子导出文件重开。在同一原始曲线上重跑质量注释、引言标定、后移背景窗和提前截尾，流量分别为 119.116、10734.303、11909.073 L/s 和空值。案例完整配置可单独复跑，程序区分基准未通过与个别场景未通过。见 `evidence/v3/field-audit.md`、原始命令摘要、校准复算、回归输出及哈希。精修后再次运行全套原入口自测，并验证无效场景保全旧报告。尚待独立终验；原始实地真值与误差分布仍未知。
