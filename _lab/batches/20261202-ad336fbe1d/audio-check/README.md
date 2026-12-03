# 两种声景的独立模型探查

在固定英文提示下，量化 CLAP 将海港版的 17 个完整片段全部判为海港，厨房版的 17 个完整片段中只有 5 个判为厨房。两版的厨房分数均值分别为 0.027 与 0.362。每段 10 秒，从开头顺序取互不重叠的窗口，末尾不足十秒的部分排除。指标来自两提示之间的 softmax，不能用于估算听众识别率。

使用 Xenova/clap-htsat-unfused，修订 c28f2883575e590e04d3146ff0713c2448d691ba，ONNX q8 模型 SHA-256 为 3f559313ec268518193101007fc0569ee4b2cfac03e369091c50adb4795f5c5d。提示词在跑分前固定，见 classify.mjs。用 FFmpeg 将两个独立版本分别转为单声道 48 kHz 裸小端浮点，再用 Node 24 和 @huggingface/transformers 3.8.1 作本地推断。将该修订的分词器、配置和 onnx/model_quantized.onnx 下载到 model/。在安装相应 Node 依赖的目录运行以下命令。

```sh
ffmpeg -i galley.wav -ac 1 -ar 48000 -f f32le galley.f32
ffmpeg -i harbor.wav -ac 1 -ar 48000 -f f32le harbor.f32
node classify.mjs model galley.f32 harbor.f32
```

V1 输入 WAV 摘要分别为 6c1d7655ba39e0d2d39d10d4b454422030e595182b8cf0631665722eb6fc5097（厨房）和 3749d1969f175fc816d28d28112501bc97294239b6b8e32410cb30a3ee01c532（海港）。[逐段原始输出](full-v1.jsonl) · [V0 两个 20 秒样段输出](blind-v0.jsonl) · [模型来源](https://huggingface.co/Xenova/clap-htsat-unfused/tree/c28f2883575e590e04d3146ff0713c2448d691ba)

## 原模型复核新一版声音

保留同一模型、提示、窗口边界、解码与比较代码。V3 厨房音轨 SHA-256 为 8d3c9448d8e22c16bb81fcb634f7cc99db23f7247420326b3b72338465c83217，海港音轨字节与 V1 相同。新版本加入 19 个厨房近场动作。厨房版判为厨房的窗口从 5/17 降到 4/17，厨房分数均值从 0.362 降到 0.276。海港仍为 17/17 判作海港。**这项模型测量没有显示厨房识别改善。** 所有窗口均属同一件作品，未测外部样本或人类听者。[V3 逐窗输出](full-v3.jsonl)
