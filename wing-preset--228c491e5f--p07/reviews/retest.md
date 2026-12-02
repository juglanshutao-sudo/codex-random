# P07 修订通知复验

评审对象为冻结提交 `087f20351def26dd01cb97150684f6fc5822898b`。2026-12-01 重新从 CLI 输出 JSON 及 HTML，以 Chromium 将四套通知渲染为 A4 并核看纸面。原报告中的实物更名、HOLD 标识两项已关闭。新增岗位筛选在仅调整顺序时还会丢失动作明细。

- **实物更名。** 重放 Garden Rehearsal 的 K1，从 Brass cabinet key 改为 Red ribbon key，筛选 wing/left 与 person/Ana。共三页。两张岗位纸均能直接读到旧名、新名及相同 ID。JSON 只含所选的两张岗位单，摘要动作与岗位有关。
- **冲突和恢复。** dress-1 → dress-2 的右台包共两页，摘要和右台详情各印一次加粗 HOLD 并注明 K1。JSON 只列 drop-1 和 again-1，后者标为新冲突，无关的 get-2 未混入。dress-2 → dress-3 同样两页，HOLD 消失，右台包明确列出新增 cross-1 和恢复的 again-1。项目 11 项测试通过。
- **仅换顺序的反例。** 取示例 dress-1，只保留 get-1、get-2 两动作。K1/K2 均从左台 SL 由 Kit 交给不同演员，把 K2 的 preset/home 也设为 SL。第二版只交换 Q1 和 Q3 的 order，保管仍合法。整份 diff 将 get-2、get-1 均判 edited。选择 `--sheet wing/left` 后，输出变成 `reordered=true`、`changes=[]`、`events=[]`。实印第一页为空的动作表，第二页只有提示顺序已改，请查当前全套执行单。左台单上没有可执行的新顺序。
- **待修。** `select_notice` 只从变化行搜集 action ID，`compare` 在纯顺序变化时仅保留布尔标记。请让所选岗位同时保留调整的动作及旧、新次序，再用上述两份剧本检验右台无关单不混入、左台人员单独看纸即可辨认 get-2 现先于 get-1。

## 顺序变更的最终复验

冻结修订 `859c1856d53d14e4be092c1f7a6da657466337c7` 已关闭上述岗位筛选缺陷。保持原反例输入与参数不变，重新启动 CLI 出单。所选左台 JSON 中事件按新顺序列 get-2、get-1，均为 edited，只有 wing/left 一张岗位页；原顺序记录为 get-1 后接 get-2，新顺序记录为 get-2 后接 get-1。实际 Chromium A4 印出两页，首页列出双动作及归属，第二页明确标出位置 3 从 move/get-1 换为 move/get-2，位置 4 反向替换。再跑改名、HOLD、恢复的 CLI 检查与 11 项仓库测试均通过。三个已报告缺陷均已复核关闭。
