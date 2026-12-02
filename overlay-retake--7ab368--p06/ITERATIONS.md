# 迭代记录

## V0 · 锚点变更可行性

假设：改名后的唯一原句仍能绑定原区间。对照按 ID 直接复用，试四条含小数点改字、两条同句交换的新版片段。运行 `python tools/v0.py`，原始输出见 `evidence/v0.json`。ID 方法漏掉改名首句，错误接受 15 metres 和两个重复句；唯一文本匹配仅接受 Listen.，保留 0–2 s。此阶段未处理 EPUB 结构、上下文或实际音频。

## V1 · 双书文件交付

增加 EPUB 容器、书脊、SMIL、带声音的两章原书、可重开草稿及逐候选拾音 CSV。可显式对应改名章节，以同文、结构、语言及单调上下文控制复用。运行 `python retake.py examples/narrated.epub examples/revised.epub new-job`，输出归档于 `evidence/v1-demo/`。14 段得 8 复用、4 复听、2 补录，复用合计 9.545 秒。六项独立进程检查包括交叉顺序、坏锚点、坏时间、人工章映射、目录碰撞及草稿重开；用标准库独立解析 XML，与原录音逐字节对照。运行 `python tests/verify.py`，实测记录见 `evidence/v1-tests.txt`。此时双书输入已贯通，听审结果尚靠下游编辑器写回；V1 仅识别叶级块，不能覆盖 div 中游离文字。
