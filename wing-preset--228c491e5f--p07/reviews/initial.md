# P07 侧台道具预置簿独立交付评审

评审对象为冻结提交 `b2db05eb12d73410ea16ce4dad1326997b6e950e` 的 `wing-preset--228c491e5f--p07`。2026-12-01 使用 Linux、Python 3.12.14 与 Chromium A4 打印引擎，复核可复用实物从演前到谢幕的纸单。**结论为修订后复验。** 回放能隔离两把同名钥匙并追到上次可信交接，纸质修订通知会隐藏实物更名，也未兑现冲突稿的醒目标记。

## 联排、冲突与重开

1. 用 README 的三个剧本执行 `audit`、两份 `diff` 和双台侧/复位 `packet`。第二版返回 2，Q4 拾取 K1 的起点要求 SR，回放在 SL，上次确认为 drop-1。第三版增加 Q3a 搬运后返回 0。A4 左右台纸各一页，抬头区标示版次、台侧、场次及签名处，行中有实物 ID、方向、执行人和勾选格。仓库 9 项测试通过。
2. 自建 Garden Rehearsal 版本，在 Q1/step 1 给 K1 增加另一人 Sol 从 SL 交给 Bo 的第二个动作。审计报两条 collision 和后续起点冲突，返回 2。导出复位 JSON 显示 K1 hold、K2 reset，纸版同样只有 K1 出现加粗 HOLD，且提示最后可信位置。对既有输出指定不存在的 `--sheet` 返回 1，文件继续可读；新进程对同一计划再出左台 HTML，与原文件逐字节一致。
3. 为复验纸上修订，在稳定 ID K1 上只把描述从 Brass cabinet key 改为 Red ribbon key，两版均能通过审计。生成 HTML 和 JSON 的 `diff`，将 HTML 实际渲染为 A4 并目检岗位页。

## 必须修订

- **道具更名没有印在修订行。** 上例 JSON 正确列出实物、Ana、Kit、reset、左右台 6 套受影响的单，其中行上的 `old.name` 与 `new.name` 不同。7 页差异纸中，实物页标题只有新名，两份台侧页、人员页的前后指令相同。左台三行均标 edited，实际看不到应改哪个道具描述。源码 `paperwork.py:191` 拼接 cue、ID、动作、人员、状态及备注时省掉 name。请让所有受影响的岗位读者都能从纸面旧/新列看见名称与 ID，复验时单独抽一张台侧页即可准确识别更新。
- **交接冲突的修订通知没有明确 HOLD。** README 约定有冲突仍可出标示 HOLD 的复核稿。对示例 dress-1 → dress-2 的整套 7 张 A4，出现“new conflict”“mismatch”和小写状态“hold”，没有一页出现醒目的 HOLD 提示。着重问题行的 `cellrow` 只用于 packet；`render_diff` 用普通文本拼接。宜直接在有未解决冲突的新版摘要和相关岗位页醒目标明 HOLD，并在修复后撤除；检查无影响的 K2 项仍有效。

## 现场取舍

Scenvori 的公开产品页描述了暗场高对比清单、按岗位与道具图印纸；BackstageOS 的岗位指南举了从另一侧退场后由专人搬回的例子。本工具的 runner 修复和纸上交接可承担后一任务。当前差异表在示例 A4 已把 Action、Edit 等列头拆成多行，左右说明文字细密，尚无剧组低照度试演。建议先用实际台侧人员隔臂阅读、辨认停用指令来校核打印布局。[Scenvori](https://nodvera.io/en/scenvori/) · [BackstageOS 道具追踪指南](https://backstageos.com/resources/guides/how-to-track-props-for-a-play/)
