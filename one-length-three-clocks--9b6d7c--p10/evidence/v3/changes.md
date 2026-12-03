# V3 · 接过同伴的位置

Carter 的《March》用两种击法区分两种速度，Reich 的《Clapping Music》里一人始终提供可追踪的恒定声部。原先的 V1 拍点对照能教听者辨认快慢两拍。真正要上手时，演奏者仍然只能与成品中自己的声音重叠。V3 把每一击的原始音色、重音与房间反射按声部留存，编制了三段开箱即用的排练材料。每遍有与入段速度相同的四拍预备；第二遍由演奏者承担交接的声部。剪刀另有 m9–14 的停手练习。所有节奏、声像和音量沿用成曲。

## 从源码重制三个示范

从项目根运行：
```sh
python src/practice.py --part rule --passage lend --mode exchange --repeat 2 --output rehearsal/01-play-the-rule.wav
python src/practice.py --part treadle --passage return --mode exchange --repeat 2 --output rehearsal/02-play-the-treadle.wav
python src/practice.py --part scissors --passage reentry --mode solo --repeat 1 --output rehearsal/03-find-the-scissors.wav
python src/verify_practice.py
```

## 检查结果

- [原始结果](practice-verification.csv)记录两处交接在每一遍的秒数。读回预备拍，四次短音在借拍段间隔 750 毫秒，在还拍段间隔 500 毫秒。每个交接的首遍与原成品相应位置逐样本相等，把独奏回加到缺席的次遍，两个声道的最大误差均为 0。
- 无预备拍的两遍对照逐样本首尾连接。剪刀独奏在主时间 0:28.875083 超过 100 PCM 单位，和分谱相差两个采样。全曲踏板缺席的回放在终止合桌时为静默。验证还覆盖三个不同声部、整曲端点、非法的单遍交替。
- 30 秒和 28 秒排练 WAV 均经 FFplay 实时播放至结束，21 秒剪刀示范也已解码核对。SDL 使用虚拟音频输出，真实听者对重拍位置的辨认及实际三人合练仍未测量。
- V1 与 V3 的完整主带 SHA-256 均为 `c83f3b9d5519a9ed88a327d76e21ab966ee803c1710c5d2571117c3672d9e97b`。V3 的可体验差别在能否交出一个声部以及循环复排。2′00″ 的正式录音未另作声音改动。
