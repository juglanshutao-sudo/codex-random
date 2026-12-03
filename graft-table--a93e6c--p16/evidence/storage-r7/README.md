# 果枝台存档恢复 · r7 执行回执

工单 `dot-v4-70-a93e6c / r7` 承接原工单 `dot-v4-a93e6c-p16-recover / r2` 的存档恢复部分。原接单固定于 [730e5218](https://github.com/juglanshutao-sudo/codex-random/blob/730e5218eadd58bb3671a9780903b7c6a52e54f5/orchestration/dot-v4-original-a93e6c/04-p16-repair-r2.json)，本轮范围见 [r7 清单](https://github.com/juglanshutao-sudo/codex-random/blob/3288b3e9f607c0be286cbc36d3826360fb62edd0/orchestration/dot-v4-full-20261203/salvage-next-r7.json)。候选从原执行工作区恢复，复用了原件归档事务、恢复选项和恢复测试。执行分支为 `dot/a93e6c-r1`，上一个远端检查点为 `7a2ee593e460a954a10a39ffed3103677479c5a1`。独立验收由 fairy/Dot 负责。

## 故障复现

园号 1601 先选备选春季委托、接甜果，再养根三次。数据库和镜像都有四手、3 分。仅截断 IndexedDB 中的主档 JSON，刷新页面。原基线和本次只读获取的 main 上，页面均显示空局，镜像此时仍有四手。一次普通养根便把两个副本写成一手。两个版本的 P16 树对象相同，均为 `d1ac006a10530a15fa97b849636003814fb4f54c`。

| 实际运行版本 | 原始浏览器输出 |
|---|---|
| 原验收基线 `dc7b5d3aa60ad5e4c31f105674fb32fa4ceb7ad2` | [base-output.jsonl](base-output.jsonl) |
| 当次 main `0904a8a1f1e1209d7e20f055bf627da239355e48` | [main-output.jsonl](main-output.jsonl) |

两次均从上述 Git 树单独解包启动，执行[原审查探针](../../docs/reviews/v4-initial/probe.py)中的 `invalid_journal` 场景。测试使用隔离的浏览器档案和本地 HTTP。

## 候选验证

- 主档单独截断后，恢复界面锁定落子。测试对普通养根按钮发出点击，数据库原文与镜像均未变化。原四手镜像在点击前后的 SHA-256 相同，查看和取消恢复也保持原值。
- 确认镜像后，四手棋谱与 3 分恢复。原件归档和新主档在一个读写事务中提交。在同一浏览器配置中重开并走第五手，前四手和已签委托完整保留。
- 在主档的 `put` 请求成功、事务提交前注入 `abort`。恢复事务中止后重启 Chromium，镜像仍为原四手，主档仍是原损坏字节，归档写入已一并回滚。另在第五手成功后中断第六手的写入，重新启动浏览器恢复至已提交的第五手；重走第六手后刷新仍有六手。
- 两页对同一坏档分别确认旧版棋谱和开新局，只有一个恢复事务获准归档。正常对局、旧版迁移和已有的双标签回归另从同一候选运行。

[本轮存档恢复测试](../../tests/storage_recovery.py) · [恢复与中断结果](recovery.json) · [正常桌面及触屏对局](normal-browser.json) · [旧档与并发回归](transfer.json)

复验环境为 Linux、Chromium 156.0.8078.79 和 Python Playwright。在项目目录执行以下命令。浏览器用例使用临时回环端口，旧测试会在运行副本内写入截图。

```sh
node tests/v0.cjs
node tests/verify.cjs
node tests/contracts.cjs
python3 -B tests/storage_recovery.py
python3 -B tests/transfer.py
python3 -B tests/browser.py
```

截断和中止为受控故障注入。验证范围是 Chromium 的浏览器存储事务、浏览器进程关闭后重开，以及桌面与模拟触屏的正常流程。物理掉电和其他浏览器未实测。

开发工作区有一次页面就绪等待超时，未定位原因。最终固定源码的两次独立临时浏览器配置都完成了同一组恢复与重新启动断言。[第二次输出](repeat.json)
