# P14 最终独立评审

**通过。** 自选种子的匿名听记现能随谱完整重开。缺失、伪装或截断音频均有非零退出状态。新加的单孔对听可以从图上找出变化，再从同相位录音逐采样核对。评审者 /root/review_audio 没有修改作品。下列检查于 2026-12-03 在 Linux x86_64、Python 3.12.14、NumPy 2.3.5、FFplay 7.1.5 完成。

通过 `git archive 98f21f729f6291d87e55a71e3f2f9cdcced14be6:empty-aperture--b32bae--p14` 独立解包。项目树为 `ee0341e50f4bf07cae15bee93cbcc6312cf6744c`。阶段问题与原试听数据见 [V1 产品评审](product-v1.md)，盘图和吹奏谱见 [首次图版盲评](blind-v1.md)。

## 种子和播放

```sh
python -B aperture.py render examples/triptych.json first --seed 7
python -B aperture.py render first/score.json reopen
diff -qr first reopen
python -B aperture.py render first/score.json another --seed -39
python -B aperture.py render another/score.json again
diff -qr another again
```

两次 diff 均退出 0，每次包括八个文件。7 对应 slip/fifth/home/fold，−39 对应 home/fold/slip/fifth。分别用 wave 解码两份 blind.wav 并按 key.tsv 重新按轨号配对，四段 PCM 与提交的默认示例逐段一致。保存的自选值优先于默认顺序，显式指定新值后仍可完整重开。

以 `SDL_AUDIODRIVER=dummy` 实际运行 `python -B aperture.py listen demo --movement 2`、`listen demo --blind`、`listen workpair --pair`，三次成功按播放时钟退出。分别以不存在的目录、纯文本冒充的 triptych.wav、仅保留原 WAV 前 177 字节的截断件运行 listen，均退出 2，依次提示缺失、无法解码、最后一帧之前截断。以上检验播放链和 PCM；真人主观听辨及实物声笛仍属作品声明之外。

## 单孔对听、孔盘局部与原谱

```sh
python -B aperture.py compare examples/triptych.json workpair --ring fold --move 8 3 1
python -B aperture.py compare workpair copy
diff -qr workpair copy
diff -qr workpair examples/one-tick
python -B aperture.py render workpair/after.json changed-album
python -B aperture.py compare examples/triptych.json colliding --ring fold --move 1 2 -26
```

原包、重开包和仓内示例的五个文件逐字节一致。after.json 重编为 36.43 秒立体声三段曲，SHA-256 为 `17c2afe142ee68441f5bf3ff2dc52c617c4c75bc1702fac2d6b6b788e29ab3a5`。最后一条有意将两个孔心移至同一处，诊断指出 fold 孔交叠，退出 2，未留下输出目录。

实际打开 evidence/v3/aperture.png，整圈标记、分行局部刻度与相位波形同时指向第八组第三孔从 682 格到 683 格。两段音频以同相位、十转每秒、共同增益和气门对齐。独立按 48,000 Hz PCM16 解码 pair.wav，共 384,000 帧单声道。A1 与 A2、B1 与 B2 分别逐字节相同，A 与 B 有差异。两段中间一秒 FFT 的最强峰都在 560 Hz。将中心一秒移位 600 帧，A 的相对 L2 差为 0，B 为 0.251277；移位 4,800 帧均为 0。取各段起始 1 秒处起算的一个稳态整圈，仅第 4,525–4,575 帧范围内的 44 个样值有变化。局部峰分别在第 4,547 和 4,553 帧，与半度位置错移相符。对听文件 SHA-256 为 `cbdadf2d2c85b9331d24ef2cadda426ed3f0b6d6b15d5f49ead5b151da23e7e0`。
