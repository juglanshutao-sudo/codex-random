# P06 场序见证 · 独立终验

**通过。** 初审 D 提出的同名卷定位问题已关闭。复核员能根据 CSV 中的相对路径找到两份源文件，逐一校验指纹，并在窗内定位场序切换。

评审者 `/root/check_b`，2026-12-02 UTC。初审 [D.md](D.md) 的 `7cab5bafa39a0443af54bc96d6bd5c41075d803e` 与终验 `61afe625692af72ea6b0cd543125c3253c0c5e91` 均用 `git archive` 提取到独立临时目录。下列命令从终验项目目录执行，D 为新建的临时输出根目录。Python 3.12.14，FFmpeg/ffprobe 7.1.5。

## 重名卷与旧报告

```sh
python -B demo.py "$D/fixtures"
mkdir "$D/box-a" "$D/box-b"
cp "$D/fixtures/top.y4m" "$D/box-a/reel.y4m"
cp "$D/fixtures/bottom.y4m" "$D/box-b/reel.y4m"
python -B witness.py scan "$D/box-a/reel.y4m" "$D/box-b/reel.y4m" --window 2 -o "$D/two.json"
python -B witness.py report "$D/two.json"
sha256sum "$D"/box-*/reel.y4m
```

旧版重演得到两行 `reel.y4m`，时段均为 0–1,960,000 µs。新版给顶场卷分配 S0001、box-a/reel.y4m，给底场卷分配 S0002、box-b/reel.y4m。分别按表内路径读取实物，整文件 SHA-256 与 CSV 匹配，前缀为 6fe1b8a6 和 b500eba0。新版 report 可重新打开本次由旧版 CLI 生成的 JSON，保留两份指纹与可区分的卷号，定位栏留空。对旧报告执行 markers 返回 2，提示重新扫描原片以获取帧证据。

## 窗内反转与外部录像

```sh
python -B witness.py report "$D/fixtures/report.json" --review-only
python -B witness.py scan "$D/fixtures/splice.mkv" --window 5 -o "$D/splice.json"
python -B witness.py markers "$D/splice.json" > "$D/markers.csv"
diff evidence/v3-markers.csv "$D/markers.csv"
python -B witness.py scan /tmp/p06-probe/foreman.y4m --window 2 -o "$D/foreman.json"
sha256sum -c evidence/v3-code.sha256
python -B -m unittest -v
```

五部演示视频共解码 300 帧，产生 6 行待复核记录。拼接片的 100 帧放入一个 5 秒窗后，有 49 个顶场与 50 个底场有效票，整窗判为分票。markers 报出顶场最后一帧 49（1.96 秒）与底场第一帧 50（2.00 秒），2.20 秒取得足量证据，未决帧数 0。标记 CSV 与随附交付样本逐字节一致。

外部录像使用本机留存的 Xiph Foreman 原文件，已与 README 的完整 SHA-256 `9b37e95ae2d06b3b173d6130965f450009216084bae12b2025248814baf057af` 核对。重新解码 300 帧后，五个窗的原始计数、时刻和判断与 evidence/foreman.json 的 windows 数组完全一致，两窗报告逐行、三窗送审。三份代码哈希匹配，3 项测试通过，含损坏媒体中止与已存在输出的保护。场序判断仍受画面纹理和运动约束。读旧 JSON 只能恢复旧版实际记录的证据。
