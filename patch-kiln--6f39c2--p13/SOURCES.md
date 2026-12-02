# 样本与使用条件

- 建筑训练图由 Daniel Büchele 的《IMG_2143》生成。scikit-learn 在 `datasets/images/README.txt` 说明 `china.jpg` 的取得日期与 CC BY 2.0 许可证。我们将随包图转为灰度并等比缩小，保存为 `examples/architecture.png`。模型权重以该衍生图的纹理块训练。[原照片](https://www.flickr.com/photos/danielbuechele/6061409035/) · [CC BY 2.0](https://creativecommons.org/licenses/by/2.0/) · [scikit-learn 样本](https://scikit-learn.org/stable/modules/generated/sklearn.datasets.load_sample_images.html)
- 持出图取自 Matplotlib 的 `mpl-data/sample_data/grace_hopper.jpg`。James S. Davis 为美国海军拍摄的 1984 年官方肖像，编号 NH 96919-KN，属于美国联邦政府公务作品，在美国为公有领域。我们转灰度并等比缩小为 `examples/portrait.png`，随后生成缺损与恢复对照图。使用其他照片作输入时，相应像素的授权取决于照片所有者。[图像档案与来源](https://commons.wikimedia.org/wiki/File:Grace_Hopper.jpg) · [Matplotlib 数据](https://github.com/matplotlib/matplotlib/blob/main/lib/matplotlib/mpl-data/sample_data/grace_hopper.jpg)

所有掩膜均按所列种子和参数生成。已发布 PNG 可用于离线训练和评估，复刻原始缩放才需要额外安装 Matplotlib。使用 Pillow 13.0.0 的 LANCZOS 重采样。`evidence/benchmark.json` 保存训练图、测试图与模型的 SHA-256。
