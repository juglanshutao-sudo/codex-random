# 独立工具评审 · 公交服务日变动账

项目 `20261202-c7a91-P06`，负责人 `/root/p06`，独立任务 `/root/review_tools`。以 `git diff --exit-code 8fb7a90 -- <项目目录>` 确认跟踪文件匹配 `8fb7a900b4413871020809100240826d76bdf27a`。审阅 `feed.py`、`core.py`、`service_delta.py`、真实资料核验脚本与提交的 CSV/JSON。

## 实际复现

```sh
python -m unittest discover -s tests -v
python service_delta.py examples/before examples/after.zip --start 2026-12-24 --end 2026-12-27 --out "$tmp/demo"
diff -qr evidence/demo "$tmp/demo"
python examples/verify_mbta.py "$tmp/20261118.zip" "$tmp/20261120.zip" > "$tmp/audit.json"
cmp evidence/mbta-audit.json "$tmp/audit.json"
```

13 项测试通过。目录对 ZIP 的报告与 `evidence/demo/` 逐字节一致，四天内四个可比组、一个不支持组、四项发车增删。另复制旧版 feed，将 `early_old` 的数值最小站序 2 的时间从 07:30 改为 06:00，并把站序 10 放在 2 前面。圣诞前夜加 `--require-complete` 得到退出 0、两项变化，旧 07:30 被移除，新 06:00 被添加，均正确归到原班次。

从 README 的运营方归档各自重新下载 19,174,090 和 19,260,088 字节。校验器通过两个固定 SHA-256，产生与 `evidence/mbta-audit.json` 完全相同的文件。11 月 25 日的同版对照有 360 个路线方向组、16,629 个匹配发车、535 个跨午夜首站，最晚 26:17，4 项取消例外。两个实际版本在所检边界没有交集，因此双方可比服务的增删验证来自可控输入。[MBTA 归档索引](https://cdn.mbta.com/archive/archived_feeds.txt)

## 需要修正

**中优先级：同样的非法站时记录因排列不同而得到相反的审计结论。** 在两份 `examples/before` 副本的 `stop_times.txt` 中，各复制 `early_old` 的站序 10 行一次。第一份将该班次三行依次排成 10、10、2，第二份排为 2、10、10。分别与原目录比较 2026-12-24，开启 `--require-complete`。前者退出 2，报第 3 行重复最小站序。后者退出 0，以 `fully_comparable=true` 报零变化。同一重复键在数据重排后被放行。这不影响合规输入的计数，但使数据编辑难以依赖错误诊断。

`feed.py:144` 在比较当前最小站序后跳过较大站序；其下一分支仅检查当时的最小值。GTFS 把班次和站序声明为联合主键。建议检查同一班次中的所有重复站序，给出对应物理行。用上述两种顺序以及合规的 10、2 重跑：两份重复输入应一致拒绝，合规的无序输入仍应返回所期望的 2 项变动。[GTFS Schedule Reference · stop_times.txt](https://gtfs.org/documentation/schedule/reference/#stop_timestxt)

结论为日期、多重集抵消及公开归档统计已复现；重复主键的确定性处理待复测。
