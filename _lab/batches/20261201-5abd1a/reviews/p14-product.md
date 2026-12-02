# P14 SpoolPlan · 独立产品、实现与交付复核

审核者 /root/p13，只读取被审代码，修复由 /root/p14 完成。V1 从提交 `0ce1ef0811ab50225c66d35f17349eace22c9abd` 使用 git archive 解出工作副本。V3 最终实测入口 `spoolplan.py` 的 SHA-256 为 `7ac5eed8391b4643fc1f95c7f502f1cb73bd6abe7930903359e5e3163d971f4d`。环境为 Linux、Python 3.12.14 和 FFmpeg/ffprobe 7.1.5。

## 实际流程与判断

| 输入 / 操作 | 预期 | V1 观察 / 最终复验 |
| --- | --- | --- |
| 示例四章重新编译到新目录，用 ffprobe 直接重开 MKA | 四个连续章节，保持特殊标题、24 kHz PCM 与母带终点 | V1 成功，实际纳秒起点 0、1001000000、1665041667、2666666667，末端 3465458333。 |
| 已存在输出目录再次 compile；在 0.49 微秒设第二章 | 原有媒体保持原样；舍入使首章归零，应拒绝新目录 | 两者退出 2；第一次旧媒体 SHA 不变，后者未生成输出；V3 再验分辨率边界同样拒绝。 |
| WAV 文件只留下头部与 48000 字节，头部仍声明 166342 PCM 字节 | 失败并保留原目录，不交付错误媒体 | V1 实际给出 verified，解码却仅有 24000 帧，而母带声明 83171 帧。V3 明确报告所需 166342、实读 48000 字节，无新目录。 |
| 以相同帧数、格式及章节的静音 PCM 替换完整 bundle 中的节目 | 审计应拒绝 | V3 的独立移植实验返回 2，指出 MKA PCM 与母带不同。正常文件与原 WAV PCM 的 SHA 都为 `91ee5cc914875e820c38d7c4e8a1060652add9477912db62fa91dbc0fa4ca5a3`。 |
| 两章标题包含 #、;、=、反斜杠、中文，最后标题以反斜杠结束。第二章起于 0.5 微秒 | 每个标题应逐字重开，纳秒起点 500，微秒导出起点舍入至 1 | V1 末标题读回多一个换行，编译失败；V3 ffprobe 显示逐字正确，纳秒起点 500。标签及 Podcast JSON 最大偏差 1/2000000 秒，MKA 与 FFmetadata 最大偏差 1/3000000000 秒。 |
| 变更 podcast.json 的第二章起点；另将第一个 title 写成两个互相矛盾的键 | 均应失败，指出冲突位置 | 初版 V3 起点异常可检出，读入器却容许重复键。最终审计报告 `duplicate JSON key 'title'` 并退出 2。 |

## 可复现操作

从临时目录中的源码副本运行。静音替换和 JSON 修改只作用于独立的临时输出。

```sh
python3 spoolplan.py compile examples/four-cues.tsv examples/four-cues.wav bundle
ffprobe -v error -show_entries chapter=start,end,time_base:chapter_tags=title:stream=codec_name,sample_rate -of json bundle/episode.mka
head -c 48044 examples/four-cues.wav > cut.wav
python3 spoolplan.py compile examples/four-cues.tsv cut.wav cut-out
python3 - <<'PY'
from pathlib import Path
import wave
Path("special.tsv").write_text("start\ttitle\n0\t#;=\\ 漢字\n0.0000005\tnext\\\n")
Path("collapse.tsv").write_text("start\ttitle\n0\tfirst\n0.00000049\tnext\n")
with wave.open('examples/four-cues.wav','rb') as src, wave.open('silent.wav','wb') as dest:
    dest.setparams(src.getparams())
    dest.writeframes(bytes(src.getnframes()*src.getnchannels()*src.getsampwidth()))
PY
python3 spoolplan.py compile collapse.tsv examples/four-cues.wav collapsed
python3 spoolplan.py compile special.tsv examples/four-cues.wav special
ffprobe -v error -show_chapters -of json special/episode.mka
python3 spoolplan.py compile examples/four-cues.tsv silent.wav silence
cp silence/episode.mka bundle/episode.mka
python3 spoolplan.py audit examples/four-cues.tsv examples/four-cues.wav bundle
python3 - <<'PY'
from pathlib import Path
p = Path('special/podcast.json')
p.write_text(p.read_text().replace('"title":','"title":"wrong","title":',1))
PY
python3 spoolplan.py audit special.tsv examples/four-cues.wav special
```

通过本地制作与重开审查。FFmetadata 的中间章标题以反斜杠结尾时有续行歧义，工具明确拒绝并指明章号；末章可以以反斜杠结尾。验证对象为磁盘上的交付文件和标准工具，未启动 Audacity 或播客托管平台。
