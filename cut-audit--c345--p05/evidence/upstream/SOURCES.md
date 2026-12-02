# 外部输入

四个 EDL 文件逐字节取自 OpenTimelineIO CMX3600 适配器测试资料，提交 4b02a6668b4ddb435bd6b8e7459e1dbd170938df。LICENSE 是同一提交根目录中的 Apache License 2.0 原文。原仓库没有单独 NOTICE。该许可适用于这些外部文件；本工具没有打包 OTIO 或 FFmpeg 实现。verify.py 保留逐文件 SHA-256 并在运行前校验。[固定提交的样本目录](https://github.com/OpenTimelineIO/otio-cmx3600-adapter/tree/4b02a6668b4ddb435bd6b8e7459e1dbd170938df/tests/sample_data) · [原始许可](https://github.com/OpenTimelineIO/otio-cmx3600-adapter/blob/4b02a6668b4ddb435bd6b8e7459e1dbd170938df/LICENSE)

- 25fps.edl 是 25 fps 的四镜头清单。
- avid_example.edl 与 premiere_example.edl 在不同位置记录素材名。二者使用 24 fps 运行。
- gap_test.edl 含间隙，在 24 fps 下分别为 16、38 帧。

evidence/handoff.edl 是本项目编写的故障注入样例，用来复现交接检查，不代表商业剪辑软件的实际导出。
