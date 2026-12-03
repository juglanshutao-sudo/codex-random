# P10 独立产品评审

评审任务为 create_batch / 20261202-f706594b80d9 的普通产品评审，执行人为 data_review，向 /root 报告。2026-12-03 UTC，Linux 6.18.64，Python 3.12.14。V1 提交 `31a07935b199c90dbfdcc86daf55d48542a9ba42`，项目树 `118a5b7b5149c9e7cad6ca913a6c557adb6b4aeb`。先使用 `git rev-parse 提交:项目目录` 确认树对象，再从 `git archive 提交:项目目录` 提取独立临时副本，以下观察均来自该版本。

## 实际操作与参照

运行 `python replay.py examples/five-steps.jsonld --pallet urn:epc:id:sscc:0614141.1234567890 --at 2024-01-02T11:00:00Z --format tree`。返回 0，树中三个下级实例为 103、104、105，诊断为 0。GS1 指南五步聚合场景的部分拆箱与该结果一致。另直接向相同 CLI 提供外部保存的 GS1 9.6.3 原始 JSON-LD，在 2013-06-08T14:58:56.591Z 截止，status=qualified，journal 保留两个观察到的子实例、清单 0 行，另有 class_quantities_excluded、observed_without_pack、root_without_packing_history 三项诊断。15 个原有测试通过，包含纳秒级顺序、重复、冲突和同刻事件。历史来源、缺失装箱证据与批量阻断的界线清楚。[GS1 原始收货观察](https://ref.gs1.org/docs/epcis/2.0.0/examples/example_9.6.3-aggregation_event.jsonld)

## 发现 P10-1 · 自定义实例 URI 误判物流容器 · 中

复制 five-steps.jsonld，只保留第一条 ADD，把 childEPCs 改成 `["https://warehouse.example/assets/00/part-A","https://warehouse.example/assets/01/part-B"]`，两者都是单件实例地址，没有作为父节点出现。在相同截点执行 `python replay.py ordinary-instances.json --pallet urn:epc:id:sscc:0614141.1234567890 --at 2024-01-02T11:00:00Z --format json`，实际退出 0，status=qualified；manifest 仅有 part-B，part-A 被标成 container_without_packing_history。期望清单两行，且各自追到同一个 08:00 的装箱事件。

is_sscc 仅根据倒数第二个路径分段等于 00 认定物流单元，连字母值 part-A 也当作 SSCC。GS1 Digital Link 的 AI 00 主键值应为 18 位数字。建议用可识别的 SSCC 形式识别物流容器，给普通 URI 保留其作为已装箱实例的身份。该问题会使用户的序列号导出少一件。[GS1 SSCC](https://www.gs1.org/standards/id-keys/sscc)

责任人为 P10 作者，发现人为独立评审 data_review。V1 可重放官方和教学样例。P10-1 已报协调者，待作者修正后复验。
