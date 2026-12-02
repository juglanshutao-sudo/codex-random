# P15 Escapement Room · 独立终验通过

评审者 P10，未参与 P15 实现。最终冻结提交 `ebedd8c5675d72b306f212460bdbafceac1e95a7`。初评的四个复现场景、V2 中间复验均在[首次评审](P15-game.md)。终验重新提取最终版本，在新的浏览器会话从第一关实际玩到第五关。

```sh
mkdir -p /tmp/af-p10-esc-v3
git archive ebedd8c5675d72b306f212460bdbafceac1e95a7 escapement-room--af1d--p15 | tar -x -C /tmp/af-p10-esc-v3
cd /tmp/af-p10-esc-v3/escapement-room--af1d--p15
node tests/engine.cjs
python tests/browser.py
```

Node 对 328 种设置的首个分歧或无误结果逐一验证。Playwright 经 Chromium 回环 HTTP 验证五章、回放隔离、解锁、恢复、声音开关、320/390px 布局，均通过。另用独立脚本按键步进，完成五章三星，先在第一关故意用默认 ÷2 制造过早敲钟。

## 四项原问题

- 桌面第十二拍缩到 320px，记录带自动滚动 85px，当前单元格右缘与容器右缘同为 x304。以窄屏直接演奏亦得到该结果。
- 声音开启后主动选中已记录的第 4 拍，振荡器创建调用从 6 增至 8，符合铜钟的两条分音；原测试亦覆盖静音状态。
- 键盘 Step 完成乐章后焦点进入 #next。终局 View movements → Escape，等待弹窗隐藏后焦点回到 #next，下一次 Tab 进入信号检查器的 summary。
- 同一断裂存档 `best:[0,3,3,3,3]` 恢复至第一关，显示 0/5 且锁住四章，排名和选章一致。

## V3 信号路径

第一关失败后从键盘启用 Locate mismatch，实际跳到第 2 拍，焦点进入 Wheel，读数为累计 2 个输入、÷2 完成一周，与过早敲钟的原因一致。

第四关完成后另查两个时刻。第 12 拍银轮接铜输出时仅累计 3 次输入，当前拍无脉冲，备选主脉冲路径则为累计 12 次并敲钟。选择 Follow brass output 后，界面定位到铜棘爪第 4 槽，本拍关闭并确实拦下释放。第 14 拍两条路径都敲钟，但实际线路只累计 4 次输入，备选线路已达 14 次。四个阶段按钮和路径比较由此区分了相同输出下不同的内部状态，实际线路一直保持铜输出。独立拍摄并打开 320px 第 14 拍的检查器图，四阶段排为两列，两个线路结果完整可读，无全页横向溢出。[随附的实际故障检查画面](../../../../escapement-room--af1d--p15/evidence/signal-path.png)
