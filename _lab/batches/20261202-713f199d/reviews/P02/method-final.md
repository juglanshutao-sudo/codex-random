# 一个坏测点 · 最终方法复验

**通过。** 评审人 /root/ledger 于 2026-12-03 UTC 从提交 `2c25922eb260121f5c63bf366cc531eaaaa9eaad` 独立恢复项目树 `1b89b74351fb7a461667273b6a97a73b50d02b0a`。运行 `python -B -m unittest -v` 通过 7 项。以种子 71302、200 条剖面、999 次重抽运行 `python -B laglab.py experiment --seed 71302 --reps 200 --bootstrap 999 --out ../r2`，所有数值产物与提交证据逐字节相同。

[初审探针](method-evidence/check.py)再次独立得到中央 +15 的主目标 MAE 降幅 0.8847462743，逐剖面最大差 4.45×10⁻¹⁶。原探针的高基数序列中，输入端点分别为 10¹⁶ 与 10¹⁶+2，首点加 1 后，补偿差分由 2 变为 1；明细正确标记实际改变，Matheron 均值由 2 变为 1.25。另用以下输入覆盖结果差分本身仍会舍入的情况。

```sh
printf 'value\n0\n10000000000000000\n' > ../round.csv
python -B laglab.py inspect ../round.csv --start 0 --shift 0.25 --lag 1
python -B laglab.py inspect ../round.csv --start 0 --shift 0.25 --lag 1 --pairs-at 1
```

理论跨界点对数为 1，实际改变数为 0，明细给出 10¹⁶ → 10¹⁶。初审所见计数与明细矛盾已关闭。对 V3 的六种情形、十二个距离，另从固定偏移向量逐对计算目标增量 Σ(mᵢ₊ₕ−mᵢ)²/[2(256−h)]。全部 72 个结构目标与导出值一致。将尖点计入结构时，同批中央 +15 剖面的 Matheron 与 CH 中位 MAE 为 0.113992 和 0.827093；换目标会反转本例的相对表现。输入首先解析为 binary64，跨方法结论受平稳高斯剖面和指定偏移模型限制。
