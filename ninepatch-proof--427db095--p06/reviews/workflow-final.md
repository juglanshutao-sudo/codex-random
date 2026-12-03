# 拉伸边线校样 · 工作流终审

**通过。** 冻结版本 `3ed29165`，独立复验于 2026-12-03 UTC，Python 3.12.14、Pillow 13.0.0。项目路径与冻结版本相同，实际编译器为 Android Asset Packaging Tool 2.19-10154469。

## 新图首看

阅读新版说明与实现前打开 `evidence/compiler-plate.png`。绿标签和引线把顶部与左边黑线分别连到 stretch X、stretch Y；玫红把底部和右边连到 content X、content Y。右侧可直接读出 120×56 按钮中的 98×38 文本区。四边用途在图中都能独立辨认，解决了上次的读图疑问。图面列出的伸缩界限采用一对数字，端点是否包含要参照 README 的半开约定。

## 首轮反例与实编边界

取首轮保存的 15×15 白底 PNG，top/left 各六个分离黑标，运行 `python -B nineproof.py many.9.png 26x26 --out proof`。返回 2，指出 13×13=169 超过 127，输出目录未创建。把同一原图复制为 `drawable-mdpi/review.9.png`，直接运行 `/tmp/p06-aapt2 compile -o flat drawable-mdpi/review.9.png`，真实编译器返回 1 并报告 `too many regions in 9-patch`。

```sh
python -B compiler_probe.py /tmp/p06-aapt2
python -B nineproof.py samples/btn_default_normal.9.png 24x48 48x48 120x56 11x18 --aapt2 /tmp/p06-aapt2 --out review-proof
python -B verify.py
```

探针的 127×1 分区编译成功，128×1、13×13 都被实际编译器拒绝，校样状态一致。将预期左内距由 11 人为改成 10，探针得到包含两个具体数值的 `padding_ltrb` 不符诊断。首轮的交接误判已关闭。

AOSP 按钮导出八个 PNG。实际资源块读出 X [5,19)、Y [4,40)、LTRB [11,7,11,11]、总分区 9，与图和清单一致。独立逐像素对比 120×56 原图和叠框图，准确改变了矩形 [11,7,109,45) 边缘的 268 个像素；11×18 的框为零面积。9 项测试通过。这里核对的是该编译器的 mdpi 资源与像素校样，未测设备显示。无未闭的首轮事项。
