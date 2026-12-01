# 文件约定 · v1

`quilt.json` 使用 `sprite-quilt/project-1`。画布尺寸和坐标均按像素计，时间为 1–65535 的整数毫秒，工程含 1–4096 帧。名字可重复，帧的身份由数组位置确定。源静态 PNG 统一解码为非预乘的 8 位 RGBA。分辨率上限是 4096 × 4096，内存需求随总源像素数增长，适合小画布像素动画。

```json
{
  "format": "sprite-quilt/project-1",
  "canvas": [48, 32],
  "frames": [
    {"name": "lift", "ms": 67, "file": "wing.png"},
    {"name": "hold", "ms": 112, "file": "wing.png"}
  ]
}
```

图集包使用 `sprite-quilt/atlas-1`。图块不会旋转。以透明度大于零的像素求包围矩形；包围矩形内 alpha=0 的像素在纹理中统一为全零。不同帧裁剪后须尺寸及四通道字节完全一致，才能共用图块。全透明帧没有图块，偏移固定为零；全空工程输出 1 × 1 透明图集。

`hidden_rgb` 是可选的逐帧透明色残差，保存 PNG 中 alpha=0 但 RGB 非零的原始颜色。一般游戏绘制可忽略此项。要实现字节级回读，先生成透明黑的整帧、放回图块，再将该字段 base64 解码、zlib 解压为行优先的整画布 RGB8 缓冲，将其逐通道加到图像 RGB 中。残差在所有可见像素处均为零；合成保持原始 alpha。

`atlas_sha256` 校验 `sheet` 尺寸下的行优先 RGBA 原始字节；`rgba_sha256` 校验恢复后画布上的同类字节。`check` 还回读 APNG 的每帧持续时间与完整像素。将 `--source` 指向原项目可检测名字、顺序及时间的变更。

`preview.png` 是无限循环的 APNG。每个源帧有一个整画布 fcTL，delay_num=ms，delay_den=1000，blend_op=SOURCE，dispose_op=NONE。预览采用整帧独立压缩，无需透明叠加，连续相同帧保留在动画中。解码器实际调度分辨率由播放端决定。
