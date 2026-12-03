# 双班放映室 · 独立终验

批次 20261202-2c70a828，评审 visual，报 /root，Dot 未参与。受审提交 8f4f0241c123114d494808d51c8c4ec7f719cc1c，从 23 个提交文件重建副本。**两班协作与逐拍解释通过；触摸与物理空格混用仍会多录一拍，需返工后复验。**

先用 view_image 独看 evidence/desktop.png 与 mobile.png，报送首看意见后才读取实现。手机首映第 3 拍写明向右遇闭门、落脚后才开门，拍谱中开门发生在下一列。桌面终映第 9 拍 A 门行显示当拍开，场景显示下一步关。门字母在角色旁边可以分辨，胶片末尾能看到「驻」。画面本身提供了重建判定因果的依据。

## 协作、回放和交付

自编触屏操作第一班 ULLR，第二班 RRRRWRR。向右连续尝试时替身先踏上 A 再离开。实际选择关键拍 3、4，随后单步走到 5，读取现场结果、落脚后的开合、开步时是否开门与胶片状态：

```text
3 第 3 拍：向右遇到关闭的 A 门，留在原格。 落脚后A 门打开，从下一拍起生效。 · ←
4 第 4 拍：向右穿过 A 门。 落脚后A 门关闭，从下一拍起生效。 开 →
5 第 5 拍：主动停拍，留在原格。 本拍前后，门的开合状态相同。 · 驻
download {'version': 1, 'stage': 0, 'phase': 'live', 'record': 'ULLR', 'live': 'RRRRWRR'}
```

第五卷第 8、12 拍的开放门不再使用向右箭头，A/B 标签清楚。桌面点击方向后空格得到 UW，普通交接按钮获焦后用空格交接正常。五卷从界面通过，现场撤拍、回放、坏文件恢复和下载再开通过。

## 仍可复现的错拍

在 390 × 844、has_touch=true、is_mobile=true 的 Chromium 中切换到未录新卷，接着触摸「↑」并立即按物理空格。预期 UW；自编连续测试中 32 次均得到 UWU，120 ms 后仍有三拍。浏览器事件记录为：

```text
pointerup(up), click(up), keydown(space on up), keyup(space on up), click(up)
32 iterations, anomalies 32
```

通用 browser_check.py 第一次也在断言手机方向带应为「↑ ·」时失败。另一次整套复跑通过，加入按键前页面状态读取也通过。变化与输入时序有关。建议保证一次物理空格在方向盘中只产生一个等待动作，再用紧邻输入的真实 tap/keyboard 事件检查；普通按钮仍需保留原生空格激活。

复验环境 Chromium 156.0.8078.79、Python Playwright 1.62、Node 24。专用副本 /tmp/umber-visual-final-relay-matinee--2c70a828--p09。执行 `node verify.cjs`、`python review_check.py`、`python browser_check.py`、`python own-final.py`、`python timing.py`。对应证据为 review-check.log、complete.log、repeat.log、own-final.log、own-final-reel.json、timing.log。未做实体带键盘触摸设备的兼容性普查，问题已在受审浏览器复现。
