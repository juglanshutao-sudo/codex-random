# 批次 20261202-a83f6b 交接复现检查

在 /workspace/lab 的本批项目副本中运行 14 项命令行工具各自 project.json 指定的命令。P06 的退出码 1 与 README 给定的示例审查结果相符，其他 13 项返回 0。P02 的完整示例生成 256 个对照，保存三份结果文件。P09 和 P10 使用两份 README 说明的本地 HTTP 入口在 Chromium 中加载。两页均显示游戏控件，无脚本或请求错误。托管 Chromium 的配置禁止 file URL，未直接检查双击打开。

16 项元数据中的 demo 文件各自在对应源码冻结提交存在。所有项目和本批 Markdown（最后扫描 121 个文件）的 322 个相对本地链接均可解析。P09–P11、P16 的 PNG 通过格式校验，P12 的三份 MP3 和两份 FLAC 经 FFmpeg 完整解码。批次报告原有分类索引相对链接仅在 main 生效，现已改指 GitHub 的 main 版目录。

对最近的实物进一步从命令行重建。P11 校准潮汐工程的七个导出文件逐字节一致。P12 的两份 FLAC 解码为与独立重渲染语句产生的 WAV 完全相同的 PCM，逐音 CSV 相同。P14 终端追踪完全一致，导出证书 JSON 数据相同。P15 使用未改名模型 examples/model.json 时，换挡表与 evidence/v3/overlap-8180-events.csv 完全一致，示例命令使用改名模型 examples/labeled.json，实际只改变 G2 显示名称。P16 对矛盾剪影执行支撑补画后的五份导出文件逐字节一致。

从仓库根目录独立运行 python -B _lab/batches/20261202-a83f6b/replay.py。全部 16 项命令清单与导出散列逐项等于 replay-results.json。python -B _lab/batches/20261202-a83f6b/verify.py --release --frozen 返回 0，计数为 16 项通过、4 项探索、5 项需求依据。

本次只检查本批工作树及其冻结 Git 对象中的用户入口与交付物，远端 main 和 coordination 的发布状态由整合者核验。
