# 两标签页草稿冲突 · r7 交接

fairy/Dot 工单 `dot-v4-70-228c491e5f / r7` 续接本批已接受的 `228c491e5f-r1-p10-draft / rev1`。原故障审查钉在隔离分支提交 `4357f53ef9a76c543b5d19905e73d88f16089ff1`。此处记录执行会话的复测，终验由 fairy/Dot 负责。[r7 清单](https://github.com/juglanshutao-sudo/codex-random/blob/3288b3e9f607c0be286cbc36d3826360fb62edd0/orchestration/dot-v4-full-20261203/salvage-next-r7.json) · [原已接工单](https://github.com/juglanshutao-sudo/codex-random/blob/f1c65db240c1f54b725c03a00eee009063ebc426/orchestration/dot-v4-full-20261203/batch-228c491e5f/03-p10-repair.json) · [原审查及输入](../../reviews/dot-r1/initial/audit.md)

在 Chromium 156 打开旧格式《雾港末班船》，让两个标签页同时持有这份草稿。A 修改第 8 秒守灯人的对白，等到页面确认保存，B 再修改同一时刻旅客的对白。分别下载两页的剧本，关闭两页，从相同地址重开，再把恢复文件与两份下载按字节比较。

| 观察项 | 原验收基线及此次检查的 main | 本次隔离分支候选 |
|---|---|---|
| P10 基线 | 原版 `dc7b5d3a` 与此次读回的 `0904a8a1` 具有相同的项目树 `27fe4ed7` | 保留原项目、文件格式及原验收样本 |
| A、B 的显示 | 两页都显示「已存本机」 | A 显示「已存本机」，B 明示冲突并提供导出副本及取回已存稿操作 |
| 关闭两页后重开 | 恢复 B 的文件，A 已确认的改词丢失 | 恢复 A 的文件，与 A 原始下载逐字节相同 |
| B 的改词如何保留 | B 覆盖主稿 | 在关闭 B 前导出本页副本。A 和 B 分别在新浏览器上下文重新导入、导出，均与原审查对应下载逐字节相同 |

[当前 main 故障实录](main-two-tabs.json) · [候选逐字节复测与实现指纹](candidate-two-tabs.json) · [回归脚本](../../tests/draft_tabs.py)

在本项目目录运行以下命令，可用临时回环端口和隔离浏览器上下文检查草稿冲突、候选的恢复操作、旧稿兼容、连续保存和事务失败。依赖 Python、Playwright 及本机 Chromium。参数指定导出和结果文件的输出目录。

```sh
python tests/draft_tabs.py /tmp/blocking-folio-r7-replay
```

操作边界是同一浏览器、同一来源的本机草稿。冲突页的编辑保留在该页，关闭前须将副本下载到磁盘。两份剧本可由舞监分别检查或手动合并。

Chromium 156 与 Firefox 153 的逐项执行结果，包括旧 localStorage、旧 IndexedDB、项目文件往返、同一标签三次排队保存与中止后的恢复，见[作者回归记录](../dot-r1/README.md)。
