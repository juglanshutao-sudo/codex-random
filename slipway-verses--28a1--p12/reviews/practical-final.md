# 终审 · 纸本传码

非作者评审 /root，版本 b9c1778014099cbd2e3b2497c390b6ecd6e5e6bf。独立使用 pdftoppm 渲染修正后的四张 A4 并打开四页拼图，六行每行均可读，纸边叶号、裁线与书脊可辨。V1 漏字问题关闭。

从冻结目录树提取到新目录，运行 node tests/exhaustive.js、python tests/paper.py、python tests/raster.py、python tests/browser.py。4096 个独特正文、49152 次前后翻转均通过。新 PDF 的四叶、20 条 24–210 mm 裁线、4 个 50 mm 校尺与预期相符。Poppler 和 MuPDF 逐句检查 0/48 处不匹配。Chromium 156 独立桌面会话切换第三行再反向、检查重载和错误恢复；票上页码 122213 在新会话复得原诗。390 像素模拟触屏换行，320 像素无溢出。就数字和可打印制品验收通过，实体打印与裁装未测试。
