# 独立实玩

/root，未参与实现。基于 68034219eeeba73b51a94f262c371e2fb5f45c35 的游戏及后续提示文字，使用实际 Chromium、390×844 触屏视口和临时 localhost HTTP。打开首屏，确认七关锁定。轻触向右再撤销步数归零。逐关通过真实按键输入合法路线。第四关完成后重载页面，当前进度和下一关按钮都能恢复。用最终按钮打开 All shifts cleared，过程中无页面错误。

| 关 | 实际步数 | 推箱 | 关闸 |
|---|---:|---:|---|
| First light | 3 | 3 | 1/1 |
| Latch lane | 8 | 4 | 1/1 |
| Two bills | 23 | 9 | 1/1 |
| Turntable | 24 | 6 | 2/2 |
| Cross tide | 31 | 9 | 2/2 |
| Dead freight | 32 | 12 | 2/2 |
| Third watch | 34 | 11 | 2/2 |
| Last departure | 53 | 16 | 2/2 |

另执行 node --test tests/core.test.js 与独立坐标状态搜索。视觉评审由先读三幅真实截图的 /root/p10 单独完成，开放闸门的识别问题已交作者修正，见同目录 review-visual.md。
