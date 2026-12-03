# P10 独立产品终验

结论为**接受**。2026-12-03 UTC，由初审同一独立评审人 data_review 在 create_batch / 20261202-f706594b80d9 执行。Linux 6.18.64，Python 3.12.14。V1 记录见 [初审](product.md)。本次从统一冻结提交 `06913d1cc43da35828d44ce2e0a2ff973739f9a0` 用 `git archive 提交:项目目录` 提取临时副本，核对项目树 `760bd322c59b1f9ea0b0166037610f3e2a75292a` 后运行。

### P10-1 复验

将 V1 的 ordinary-instances.json 原样提供给 `python replay.py ordinary-instances.json --pallet urn:epc:id:sscc:0614141.1234567890 --at 2024-01-02T11:00:00Z --format csv`。本版返回 0，导出的 /assets/00/part-A 和 /assets/01/part-B 两行均指向 08:00 的同一装箱事件，状态 replayed，0 项诊断。原问题已关闭。

### V3 两个时间点的成员与举证

运行 `python compare.py examples/repack-shift.jsonld --pallet urn:epc:id:sscc:0614141.1234567890 --from 2024-01-02T08:00:00Z --to 2024-01-02T14:00:00Z`，分别使用 JSON、CSV 输出，与例子两份成品逐字节相同。重开后两个端点各 5 个叶节点，期间共 8 个序列。两个新增、两个只在期初，一个换路径、一个离开后返回、一个仅在期间出现、一个不变。检查 returns 的两条 transition 为 left_manifest 和 entered_manifest；temporary 的顺序相反。独立遍历 evidence 里的每条原文件路径与数组下标，所指原始 eventID 全部与引用键相符。

直接对 GS1 9.6.3 原始 JSON-LD 运行 compare，自该日零点至唯一的 2013-06-08T14:58:56.591Z 事件。返回 qualified，counts={}，保留 root_without_packing_history、class_quantities_excluded、observed_without_pack；来源中的观察与重量未产生伪造的实例变动。27 项测试通过。

**终验接受。** 货品重新装入、仅途中进出和换箱均有独立可查的时间证据，两个端点件数相等时仍能读出实际操作。输入历史覆盖范围继续限制可推断的实物情况。[GS1 原始收货示例](https://ref.gs1.org/docs/epcis/2.0.0/examples/example_9.6.3-aggregation_event.jsonld)
