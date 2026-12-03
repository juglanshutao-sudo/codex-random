# P08 V3 独立复验 · 私有 WIF 和循环脚谱

评审 /root/workflow_review 未参与候选设计或研发。冻结提交 `7e11db406b284c70119e561bed7213c7007acccc`，仅复制该提交的快照到 /tmp/05f-workflow-v3 执行。Linux x86-64，Python 3.12.14。初评见 P08.md。

**结论：通过。** 将上轮同一份带无等号厂商文本的 WIF 送入编译器，另从 verify.py 读回两份 WIF，均成功。6 梭 × 8 根经线全部 48 个交点相同。另将私有段插到 THREADING 前，在其后的正常段写入超出三框的第 5 框。编译返回 2，明确报 THREADING[1] 越界。两处读者均正确回到结构段。查阅 wif.py、verify.py、treadle.py、solve.py 的解析、导出与循环动态规划。

```sh
python -B treadle.py /tmp/05f-review-workflow/private.wif examples/two.json ../priv-cycle --cycle
python -B verify.py /tmp/05f-review-workflow/private.wif ../priv-cycle/woven.wif
python -B treadle.py examples/tim14.wif examples/ten.json ../tim-cycle --budget 1000 --cycle
python -B treadle.py ../own.wif ../own-loom.json ../own-cycle --budget 1000 --cycle
```

**循环代价独立核对。** Tim 的公开原列到缩减列有两脚同时踩的动作，如原第 2 列对应 5+9；文中明确提醒跨距的影响。以各原列各踩一次的示例加闭环，1000 块绑法预算得到 feasible，5 次双踩、26 格，224 个交点一致。另造一份三综三踏板、左右邻接两对可同踩、五梭综框位掩码 3/1/4/2/6、反穿综 3/2/1 的 WIF。独立枚举 8³=512 个有标签绑法，再枚举每行所有左右脚姿态、动作及整个闭合脚谱，最优成本为 (2,4)。CLI 给出 optimal、2 次双踩、4 格；首姿 (1,2)、末姿 (2,3)，回程 2 格在四格中，逐梭据 CSV 绑绳复原五次提综，15 个经纬格相同。

**无解边界。** 禁止四框六梭小样的双踩后，仍可产生状态报告，退出 3，三种非空梭口超出两种允许动作。13 项测试全部通过。全操作为数字重演，脚距、绑绳干涉及空踩舒适度尚需织工在具体织机上确认。没有新增阻断问题。 [Tim 原始表](https://www.cs.earlham.edu/~timm/treadle/example3.html) · [WIF 私有段](https://asunder.co/app/bower/articles/wif-file-specification)
