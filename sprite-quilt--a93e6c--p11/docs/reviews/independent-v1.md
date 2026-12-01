# Sprite Quilt 独立运行评审

评审对象为 20261201-a93e6c-P11，评审人 /root/review_runtime，2026-12-01 UTC。用 git archive 从提交 0a4adfbb4153a2ca20b6f33bc91729edb84bf5f5 的 sprite-quilt--a93e6c--p11 单独解包。Linux 6.18.64 x86_64、Python 3.12.14、Pillow 13.0.0、FFprobe 7.1.5。源码、快照中的素材及预存证据保持原样。独立输入输出均在临时目录。

**结论**　逐帧编辑、裁剪平移去重、导出 APNG、离线回读及再编译在实测动画上成立。一个合法时长能让生成物无法通过自己的校验。建议修正后通过时长验收。

## 实跑与参照

运行了 `python -B evidence/v0_probe.py`、`python -B tests/acceptance.py`，再对照 `quilt.py` 的 split_pixels、shelves、write_preview、reconstruct、verify，核查 `docs/format.md` 和源、产物 JSON。V0 相邻相同帧从 3 条变成 2 条。V1 灯蛾样例恢复 8 帧、858 ms，图集 1846 像素、3 个图块；FFprobe 给出八个起点。独立构造与命令的原始记录及完整复现场景在同组运行日志。

1. 新建 13 × 7 四帧工程。前两帧相同，第三帧把 alpha=1 的像素从 (2,4) 平移到 (11,0)，第四帧全透明；给三种画面各放一枚透明非黑 RGB。时间分别为 1、65、511、65535 ms，前两帧同名。运行 new/build/check，在 3 × 3 图集中只占 1 个 1 × 1 图块。独立读取 PNG 块、校验 CRC，以有理数核对四条 fcTL 时长。
2. 移走原工程，删除预览，只留下 atlas.png 和 atlas.json 运行 restore。四帧的名字、时间、顺序及全画布 RGBA 字节与原输入一致。重新排序，把第三帧颜色改成不透明新色、时长改为 17 ms。再次 build/check 得两个图块及顺序为 65535、17、65、1 ms 的预览。
3. 使一像素图块无空间容纳两侧间隔，`--max-side 2` 明确失败且没有留下输出目录。扩大上限后复用原路径成功。将映射偏移改到画布外时 restore 同样拒绝，恢复有效 JSON 后原路径可正常重试。

公开需求明确区分源帧时间线与实际共享纹理位置，其探测还包括平移、相邻相同图、空帧。Aseprite 支持图层、标签及导出开关，libGDX 提供可配旋转、边距与宽高限制。此项目针对单层 PNG 和单页最近邻纹理，面积优势基于具体样例。已直接检查 W3C 对 fcTL 延迟分子分母的规定。[公共需求 #48](https://github.com/aigengame/aseprite-automation/issues/48) · [Aseprite CLI](https://aseprite.org/docs/cli/) · [libGDX TexturePacker](https://libgdx.com/wiki/tools/texture-packer) · [PNG 规范 §11.3.6](https://www.w3.org/TR/png/#fcTL-chunk)

## 问题

**中，合法毫秒时长导致验证误报。** 任取一张小 PNG，运行以下三条。前两条退出 0，最后一条退出 1，报 APNG frame 1: duration mismatch。

```sh
python quilt.py new one frame.png --ms 1001
python quilt.py build one/quilt.json onebundle
python quilt.py check onebundle --source one/quilt.json
```

直接解包 fcTL 得 1001/1000 秒。Pillow 的浮点毫秒为 1000.9999999999999。quilt.py 第 248 行用严格相等比较，按所用解码器算法枚举 1–65535，共 1472 个合法值存在这一差异。此问题影响 check 的判定，源动画在该例的时间数据正确。可按 fcTL 的有理数验证或限定足够小的解码浮点误差，并增加一个超过 1000 的对应回归用例。

**低，元数据滞后。** 此提交的 project.json 仍登记为“已登记，研发中”，同一快照已包含可运行 V1 的样例和证据。结论仅针对上述 SHA；未评价后续变更或未运行的编辑器。
