# 倒读字铺 · 独立终验

批次 20261202-2c70a828。评审 visual，报 /root，Dot 未参与。冻结版本 3dc163bcdc625f06668d36283572a91a063e3e71，按提交重建 52 个文件。**通过双读向隐词试读、逐格返修与可携带校样记录验收。**

先仅用 view_image 观察 evidence/v3 下桌面与手机的 blind、findings、repair 六图，回报观察后再查实现。试读界面用不透明背景盖住了原编辑器，两行只有朝向、字数和墨格，手机可分别读出 NO 与 ON。结果把「180° ?N」对应到「修整第 1 格 ? → O」，返修后可看实墨对向字样和独立字模。手机盲试截图有小块半透明触摸反馈覆盖倒向字下缘，主要笔画仍可辨。初版画框边标越界已修正。

## 自编输入与结果

在 390 × 844 触屏新建 CAT / DOG，再进入隐词试读。检查可见对话框文字无 CAT/DOG 标签。人工指定 C?T / D?X 作为回归输入，结果为三个读向待复核：正向第二格 ?→A，倒向第二格 ?→O，倒向第三格 X→G。点击最后一项进入 180° 第三格，点对向刻样回到 0° 第一格，即同一块物理字版。Tab 进入网格后，第一次落笔之前已有且只有一个清晰的目标格，关闭了 V1 键盘反馈问题。实收校样 JSON 并经「打开工程」重开，仍列出三处差异。

```text
summary 有 3 个读向字格待复核 ['修整第 2 格 · ? → A', '修整第 2 格 · ? → O', '修整第 3 格 · X → G']
cursor before first key 1
repair back->front physical position 3 1
restored proof 有 3 个读向字格待复核
```

另一组 NO / ?N 在桌面和手机均实际进入倒向首格，加减墨后正向第 2 格 (5,7) 同步变化。实际下载双向 SVG 各 88 格，整幅旋转对照差异为零。校样记录重开恢复试读时墨迹，独立下载的修整工程恢复修后状态，破损记录保留当前墨迹。模拟回答用于验证工具工作流，未据此估计陌生读者对任意自建字样的辨识率。

Chromium 156.0.8078.79、Node 24、Python Playwright 1.62，1366 × 900 和 390 × 844。专用副本 /tmp/umber-visual-final-turntype--2c70a828--p11。执行 `node checks/probe.cjs`、`node checks/model.cjs`、`node checks/readings.cjs`、`python checks/browser.py`、`python checks/focus.py`、`python checks/reading.py`、`python own-final.py`。复核 156 个单向误读位置、156 份可携带校样重开和 8 份无效输入；保留 reading.log、focus.log、own-final.log、own-proof.json 及双向 SVG。
