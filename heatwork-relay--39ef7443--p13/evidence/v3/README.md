# V3 · 断点与替代回放

V1 的提示只给下一拍或宣告无解；V2 修复小屏截止提示；V3 增加对真实动作记录的因果定位。沿当前动作历史从后向前寻找仍具有可赢后继的最后一个决策，以玩家实际的器位、点数、交期与队列分别推进原动作和替代动作。界面标出两条走法各自的补位或候补结果，并提供可逐拍前后的完整胜利见证。试读使用独立的回放索引，原局、历史码和个人纪录均不受影响。

在同一换位下，实际交件时先尝试“只延后交件”；如不可行，则取可赢选择中余程最短的。只有同一换位的选择全无解才改变换位。保留换位的优先级可能使替代方案长于全局最快解，界面给出这条见证自己的真实完成拍次。

## 实测

- Node 九项检查均通过，覆盖计量、FIFO、截止与超窗、四册最优、输入校验以及在多走一拍后回溯到更早的致败动作。见 tests.txt。
- Python 从四册初态遍历所有可解状态，从每个此类状态枚举合法操作，包括直接结算失败以及仍可继续但已无解的后继。41、63、164、91 条边跨过了可解性边界。将这些真实前缀交给 JavaScript 诊断，再用独立的 Python 转移对返回的 **359 个替代证书** 逐拍回放，全部交齐；状态与边数见 fork-certificates.json。此枚举对等价状态取一条前缀，不穷举相同状态的所有历史排列。
- Chromium 156 桌面与 375×667 触屏模拟均在第三册依次执行 L-、LB、RD、L-。第 4 拍还能操作，提示定位到第 3 拍。原动作给霁蓝罐补入三号架，替代 R- 让其继续候补。试读每一拍到齐单，退出后的回放码逐字保持原样。另一路走到超窗后，结算栏也定位第 3 拍。实际撤销并走 R-、LA、LC、LD、LE 后完成；重新导入死局记录仍能打开同一诊断。详细动作在 fork-ui.json。
- 已打开桌面与手机原图核对两条实际/替代走法的文字、补位位置及试读控制；未做实体手机或人类首次体验研究。全四册浏览器回归与 V2 到期回归输出另存为 campaign/ 和 deadline/。

## 重跑

```sh
node tests/engine.test.js
PYTHONDONTWRITEBYTECODE=1 python tools/check_forks.py
python tools/check_fork_ui.py --output /tmp/heatwork-forks
python tools/check_deadline.py --output /tmp/heatwork-deadline
python tools/browser_check.py --output /tmp/heatwork-campaign
```
