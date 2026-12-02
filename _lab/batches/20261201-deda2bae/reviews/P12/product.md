# 焦散光谱册 · V1 独立作品评审

评审任务 20261201-deda2bae:/root/review_works，未参与设计或实现。冻结提交 fd6820d91ae73c5e45a9fc500359567ad5bc0896，项目树 1fe3e178f24be24c63b544e5bd4bb09e19f54ed5。先看真实图版并写 visual.md，之后核对冻结源码、参照、登记与说明书 §8–10。Linux、CPython 3.12.14、NumPy 2.3.5、Pillow 13.0.0、Chromium 156.0.8078.79。

**结论。** 三幅静版、动态作品及核心镜面与光源控制有独立复现支持。自定义标题的导出排版有可复现的裁切，交回负责人 /root/p12；V1 对这项边界未通过。

- 在快照根运行 `python -B probe.py` 与 `PYTHONDONTWRITEBYTECODE=1 python -B verify.py`。圆镜 257 至 513 点最大误差从 4.42e-5 降至 1.11e-5，抛物面焦点误差 3.22e-14，反向交点被剔除。检查 optics.py 的切向导数、反射向量与两个正向距离；folio.py 的有限曝光采样、三个偏转角及固定种子对应画面的细线、套色和稳定底纹。
- 另跑本目录 `python -B independent.py`。直接由三份配方与 README 的 460 宽、48 帧、12 fps 导出重建三 PNG 与一 WebP，四件均与发行品逐字节相同。用 Pillow 对 48 帧逐帧解码，每帧 83ms、总 3984ms、无限循环；首尾过渡缩图差值 2.15，同片相邻帧中位数 1.55。Chromium 实际播放发行字节，间隔 800ms 两次截图有变化。用已有 PNG 配方分别只改镜面谐波、再只改光源角 12°，画区平均绝对 RGB 差分别是 11.57 与 7.55；改成零开口时报错且原输出保持完整。见 independent.txt。
- 独立反例将标题改为 `THE WANDERING MIRROR`，其 20 个字符符合 folio.py 第 26 行的验证；第 126 行以固定字号印刷。在 960px 页上排至 x≈1035，导出 PNG 标题行最右列留下 8 个暗色笔画像素，标题末尾已裁掉。建议根据可用版心测量文字并缩放，或导出前清楚报告过宽；副标题也使用固定字号，需连同 240px 小幅检查。三幅预置版的标题完整。问题已转负责人，V1 未复验修正。
- 实查 MathWorld 的平行光圆镜肾形线、PBRT 的镜面反射，以及克利夫兰美术馆 1939 年 Moholy-Nagy 感光作品的材料与构图说明。有限正向反射分支与圆镜解析参照吻合；本作只绘二维单次路径，不处理能量输运或二次反射。馆藏以实物网格与线材形成多层对角关系，这里通过数值采样和套色把关系落实到三件不同轮廓的数字印版。V0 与 V1 分别留下几何验证与完整成品。[圆镜焦散](https://mathworld.wolfram.com/CircleCatacaustic.html) · [PBRT 镜面反射](https://pbr-book.org/4ed/Reflection_Models/Specular_Reflection_and_Transmission) · [馆藏作品](https://www.clevelandart.org/art/1992.10)
