# 独立终审 · FDEEP-AD33-P11-R1

**通过。** 我从 Git 提交 `db3386408e501be22d20544615589071abd6f608` 单独导出 P11 树 `603f190de162f3b4fb9a0c3c73c057a08b954016`。在 Linux 的 Chromium 156.0.8078.79 实际运行匿名网页，检查正常操作、受损响应和真实下载。桌面为 1120×900，窄屏为 360×780。本轮字段均为空或标为 TECH_ONLY。人体听觉和场景识别结果仍待验。

基线取自 `2cb25abb990d5c673b575d37a2c48078cc350a00` 的项目树 `61f98b106aa60ab1292efde0f5596e4551d25089`。当时尚未播放或填写即可揭晓。跨段播放在导出里丢失先后顺序。中间版纠正了这两点，随后又因 Chromium 对截断文件发出假完播事件而退回。[基线独立实测](initial-review.md) · [基线两视口记录](baseline/summary.json) · [中间版失败证据](candidate-return.md)

## 正常流程

两种顺序都实际触发了相同操作。先在第 2 段送一次错误响应，再重试，在播放约半秒时切到第 4 段。第 4 段先让 B 自然播放到尾，返回第 2 段检查门槛，再到第 4 段让 A 自然播放到尾。零播放、失败、半途切换和只完成一侧都不能揭晓。点击核对后又取消，场景答案和返回署名演出的链接仍隐藏，浏览器也未请求演出谱。第二次核对后确认，才加载演出谱并开放第 4 段原声。

确认前填写 A 与共同声音字段，B 留空。确认后实际切遍全部六段，18 个首次回答字段均只读，尚未填写的段保留空白。新写入的补记只出现在 post_reveal_note。此时访问其余五段只看到各段自己的状态。桌面和窄屏均能操作、下载且无横向溢出。[桌面揭晓前](final-chromium/ab-blind.png) · [窄屏揭晓后](final-chromium/ba-revealed.png) · [两屏请求和事件](final-chromium/report.json)

核对浏览器请求、下载的 JSON 和文件摘要。两种链接分配不同的场景源，实际点击次序均为失败的 02/A、重试的 02/A、04/B、04/A、04/原声。第一次尝试没有播放序号；四次真实 playing 分别记录为 1 至 4。源路径、请求字节摘要、位置、是否已揭晓及跨段顺序均与实测一致。正常第四段匿名样本各播放 9.21 秒，原声是在揭晓后人工点击按钮才开始。[桌面导出](final-chromium/ab-after.json) · [窄屏导出](final-chromium/ba-after.json) · [独立核算摘要](fingerprints.json)

## 受损响应与媒体

在相同的两个第 4 段文件上，分别返回真实文件的前 30,000 字节，以及只改变编码器元数据一个字节的等长合法 FLAC。两类共四次尝试全部记录 hash_mismatch。收到的摘要与独立对实际返回内容计算的摘要相等。四次均没有播放序号，进度为零，揭晓按钮保持禁用。正常文件重试成功。这次核验区分了请求指定的发行源与实际收到的响应体。[截断响应](short-fixed/short-response.json) · [等长替换](same-size/short-export.json)

用 FFmpeg 独立解码整个发行文件。两个母带各减其场景背景声部，均与同一共享声部逐帧相等。六个源样的 PCM 摘要均相符。六组窗口的共同锚点均位于第 192,000 帧（4.000 秒）。逐一比较由母带按范围、增益得到的两轨和由干声样本所得的第三轨，18 份发行 FLAC 均为零整数样本差。另从空目录重建，40 个发布文件与冻结目录逐字节一致，含全部页面引用的脚本。[源音核验](final-assets.json) · [完整重建摘要](final-rebuild.json)

## 重放

需 Python 3、NumPy、Playwright Python、PATH 中的 Chromium、FFmpeg 与 FFprobe，并按作品说明安装生成依赖。令 PROJECT 指向被审代码提交的项目目录，在交付检出中的本报告所在目录执行。输出放在空的 OUT 目录。

```sh
python3 -B replay_browser.py "$PROJECT" "$OUT/final-chromium"
python3 -B short_response.py "$PROJECT" "$OUT/short-fixed"
python3 -B short_response.py "$PROJECT" "$OUT/same-size" --mode same-size
python3 -B verify_exports.py "$PROJECT" "$OUT"
python3 -B verify_sources.py "$PROJECT"
python3 -B "$PROJECT/tests/rebuild.py" --out "$OUT/rebuild.json"
```

独立评审 p11_r1_independent。签署范围为发行资产、桌面与窄屏 Chromium 传输、匿名交互及导出。技术输入未用于填补或改写真人记录。
