# P11 保存反馈与跨浏览器配方独立复验

2026-12-02 UTC，评审者 `/root/p14`。使用隔离副本、自拟操作脚本及 Chromium 156.0.8078.79，经 localhost 实际访问和下载。复验时的 folio.js、study.js、zip.js SHA-256 依次为 `efff04b7aa389ad183578db686477c7d0aac7025d23b77548f212344e0e1653d`、`0132a1de40a06cc87435ce4f8a38ef0fb528ffec213eae1b4de2bdd9ce76b588`、`76d0ab42bda78a87ffa03d2a19f7744d023a7e329c62c7c698e9ce0e9c0371ff`。

| 操作 | 现场结果 |
| --- | --- |
| 手机宽度选第二个作品，水平拖动 47 px、降低版角、打开局部两倍放大、隔离 B 版 | 预览 viewBox 为 225 137.5 450 275，A 确实隐藏。 |
| 用三个空格作校样名，按保存，随后改名 Round-trip 并再次保存 | 首次字段校验失败，弹窗可见“Enter a name with at least one visible character.”。改名后计数变成 1。原缺陷关闭。 |
| 导出 ZIP，在无本地储存的第二个浏览器上下文首先打开不合规文件 `{}` | 新环境计数 0，原作品 Lunar relay 仍在。弹窗解释所需版本，允许重新选择。 |
| 在同一弹窗打开刚导出的 ZIP，再导出；随后单独打开其 recipe.json，再导出 | 恢复 Tidal hinge；三组 recipe.json、A 版 SVG、B 版 SVG 分别逐字节完全一致。配方相位 202.0681818181818°，原 ZIP SHA-256 为 `c5d3cc6ec1a6716a1b4be247d765586f9e17fbc96f236af0bf5e536f717c5db8`。跨环境精确恢复问题关闭。 |

重新逐张查看桌面、手机和手机细节图。拖动提示已改成清晰的普通正文，手机单独排在分版与局部放大控件下方。细节图能辨识环交叉处的间隔，套准图保持整页。桌面、手机、手机细节 PNG SHA-256 依次为 `37815ed274f5dca2ab40f78685ca18160510160ec8a36468508a870a080e1576`、`6719e154da1cf565fa391a8226131553f7178bdbbb70d7797ac5ea01951817a0`、`e7e806e73d1e7e89c21ec9f20083df5e612a6d199cb2d7c38764ad0c34e14fd7`。实测覆盖数字制版、导入与导出，未实体出片。

复现方式为 `python3 p14_recheck.py /path/to/moire-folio /tmp/p11-check-output`，需 Playwright 与 /usr/bin/chromium。 [独立脚本](p14_recheck.py)。
