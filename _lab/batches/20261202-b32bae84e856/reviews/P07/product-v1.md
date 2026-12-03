# P07 · 晶胞体积复核台产品评审

**判定：选块复核、协方差假设与修正后重开通过。完整投稿文件在批量入口有一处可复现的状态判断问题。** 论文原件中的 12 个晶体结构均成功计算，另附的期刊元数据块却被列入“缺少名义参数”，使整个命令以失败退出。

非作者独立实测于 2026-12-03。评审对象为 V1，提交 `ba83e221ecc55c263254053181c03163147c4b0f`，项目树 `448d8321e8e5c10a17d4508ed272385e84409153`。由 `git archive <提交>:cell-volume-desk--b32bae--p07` 取得新临时副本，以同提交 `briefs/P07.md` 为用户工作流依据。环境为 Python 3.12.14，外部体积核对使用 Gemmi 0.7.3。

## 抄录修正和重开

```sh
python3 -B -m unittest discover -s tests -v
mkdir reviewed
python3 -B desk.py correct examples/transcription.cif --block compound_2 --set 'volume=1267.74(10)' --out reviewed/rev
python3 -B desk.py review reviewed/rev/corrected.cif --block compound_2 --json > reviewed/reopened.json
cmp reviewed/reopened.json reviewed/rev/after.json
```

12 个测试通过。修订记录定位于第 11 行第 21 列。将 `1297.74(1000)` 改成 `1267.74(10)` 后，CELLV01 从 A（比值 1.0236655715751029）变为通过（1.00000138），CELLV02 从 A（绝对差 9.897485682980934 Å³）变为通过（0.000632304687 Å³）。重开后的 JSON 与修订包的 after.json 逐字节相同。两项检验分别比较体积比和按申报体积计算的独立误差，与 IUCr 公开流程的这部分相符。[CELLV01](https://journals.iucr.org/services/cif/checking/CELLV_01.html) · [CELLV02](https://journals.iucr.org/services/cif/checking/CELLV02.html)

向同一立方输入依次传入两种模型，运行 `python3 -B desk.py review examples/cube.cif --block cube --model examples/shared.json` 与对应的 `independent.json`。二者体积同为 1000 Å³，标准不确定度分别为 6 和 3.46410162 Å³；两者的 CELLV02 独立参照仍为 3.46410162 Å³，告警 C。把副本中的 gamma 从 90 改为 180 后，`review` 退出 1，状态为 invalid；再用 `correct ... --block cube --set 'gamma=90' --out reviewed/repaired` 返回 0，重算 JSON 再次与 after.json 一致。

## 完整论文附件

使用 Abrahams 等 2024 年公开论文的完整补充文件，本地副本为 `/tmp/p07-jx3083.cif`。实测 12,052,612 字节，SHA-256 为 `e2b329ee9cad395888c3d44ab98a30cbae25306f1d82c12c82d4d0f3093147cf`。下列命令可用相同原件复跑，末条使用本机独立安装的 Gemmi。[论文及 CIF 附件](https://doi.org/10.1107/S2053229624004534/jx3083sup1.cif)

```sh
python3 -B desk.py list /tmp/p07-jx3083.cif
python3 -B desk.py review /tmp/p07-jx3083.cif --block compound_3 --json > reviewed/compound3.json
python3 -B desk.py review /tmp/p07-jx3083.cif --json > reviewed/all.json
# 记录上一命令的状态后继续
echo "$?"
PYTHONPATH=/tmp/p07-gemmi python3 -B tests/check_publication.py /tmp/p07-jx3083.cif > reviewed/oracle.json
```

另选未节录演示的 compound_3，在原件第 40025 行第 18 列读到申报值 `1179.86(15)`。计算得 1179.8666003935932 Å³，默认六参独立模型得 s.u. 0.14073718986064795 Å³。CELLV01 比值 0.9999944058136817，CELLV02 的绝对差 0.009263490500271948 Å³，两项均通过。12 个结构对 Gemmi 的最大体积绝对差为 4.547473508864641×10⁻¹³ Å³。Gemmi 复核覆盖名义几何；作者的精修协方差和期刊完整投稿流程未在此轮验证。[Gemmi UnitCell](https://gemmi.readthedocs.io/en/latest/cell.html#unit-cell)

## 待修订的全文件判定

`list` 列出 compound_1 至 compound_12 和 global 共 13 块。全文件命令第三行实际退出 **1**。其 JSON 中前 12 块均为 `calculated`，最后一块为 `{"block":"global","status":"incomplete",…}`，并输出 `缺少名义参数：a, b, c, alpha, beta, gamma`。查原件可见此块仅承载期刊日期、DOI、作者等出版信息。投稿者若在批处理程序中按退出码退稿，将收到一个指向出版信息的晶胞错误。

源码中 `cif_input.parse` 为每块建表，仅对受支持晶胞字段存值，`tests/check_publication.py` 以 `if not fields: continue` 跳过空表；正式 `desk.snapshot` 对所有块调用 `volume.review`，而 `main` 只要遇到非 calculated 块即返回 1。因此外部数值验收和全文件产品入口对同一原件的处理不同。README 对当前退出码的说明准确，缺口在批量投稿的使用体验。

**改进与复验。** 批量结构复核可将明确的纯出版信息块单列为跳过，仍在报告中写明块名与原因。对无晶胞字段但类型不明的块应给出明确范围，对有任一晶胞参数而缺其他参数的块继续报告不完整。用上述原件复验，期望 12 个成功、1 个元数据块及可区分的整体成功状态。再移除 compound_3 的 gamma，应仍能获得字段级缺失和非零退出；显式选择不存在的数据块也应继续报错。
