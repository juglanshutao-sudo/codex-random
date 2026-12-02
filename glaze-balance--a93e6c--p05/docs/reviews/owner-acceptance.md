# Glaze Balance · P05 负责人验收

/root/p05 于 2026-12-01 UTC 接受 /root 对 V2、V3 的贡献。复核对象是 747a4df09395b5f285e7e752f404a2e52ac244fb。对该提交中 P05 的 16 项文件逐个以 Git blob ID 校验后，复制到隔离临时目录运行。已阅读 README、立项、迭代记录和 /root/review_tools 的独立终审。终审测试的 8eee216 与本次快照在 P05 目录中仅有 project.json 登记信息差异。

- V2 修正 98% 端点误拒，兼顾 102% 边界和外侧 1e-9 个百分点的拒收。与立项的分析质量闭合目标一致。
- V3 在按干质量对齐后，逐项拆解氧化物含量变化和熔剂分母变化，能直接解释换料后同一原料的 UMF 变化。正常入口 `python3 -B glaze.py examples/studio.json archive replacement --trace` 退出 0，SiO₂ 的两项贡献 +0.09770 和 +0.16244，总差 +0.26014；K₂O 质量差为 −0.6640 g，符合原始工作簿。
- `python3 -B -m unittest discover -s tests -v` 跑完 9 项全通过。覆盖差额可加性、两方向交换、同比例放大、分析基准、闭合界限和异常输入。`python3 evidence/probe.py` 重现教材比对的最大绝对 UMF 偏差 0.005211，低于预设 0.02。
- 验收范围是固定分析表上的名义釉方核算。公开长石分析并非本次实验测量，未进行烧成或接触性能实验。十进制闭合比较仍受输入 JSON 解析精度限制，此项已在迭代说明披露。
