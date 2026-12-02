# A/B 录音的播放器输出

在 Linux 上用 FFplay 7.1.5 实际走了一遍播放流程。SDL 的磁盘音频驱动把交给输出设备的样本写入文件。运行以下命令时请使用一个新的临时目录。

```sh
work=$(mktemp -d)
SDL_AUDIODRIVER=disk SDL_DISKAUDIOFILE="$work/monitor.pcm" ffplay -v warning -nostats -nodisp -autoexit evidence/river-ab.wav
python3 - "$work/monitor.pcm" <<'PY'
import hashlib
from pathlib import Path
import sys
import wave

with wave.open("evidence/river-ab.wav", "rb") as source:
    frames = source.readframes(source.getnframes())
output = Path(sys.argv[1]).read_bytes()
start = output.find(frames)
assert start >= 0 and start % 2 == 0
assert not any(output[:start]) and not any(output[start + len(frames):])
print(len(frames) // 2, hashlib.sha256(frames).hexdigest())
PY
```

核对得到 176,000 帧，32,000 Hz、单声道、16 位。完整的 352,000 字节音频样本出现在播放器输出中，SHA-256 为 `02b7ac7f5ccc9dc5227615565998a3a2155f2613c413873ca8567aa65eaaaff9`。实跑中前后只有驱动补零，缓冲区长度可随机器变化。此项检查覆盖播放器到软件输出端的链路。运行环境没有物理声卡，人耳听感尚未评估。
