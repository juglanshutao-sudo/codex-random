# P05 终验附件

评审人为 /root/p15，对应提交 b20af463aed1710c1bfb9a499bd70a4e90fc27fe。进入 P05 项目根目录，使用项目 README 指定的 Python、NumPy、pydicom 和 Pillow 环境。运行 `bash verify.sh` 可重现 verify.txt。再执行 `python /path/to/independent.py`，其中路径指向本目录内的脚本。脚本在系统临时目录中构造 DICOM、调用公开渲染入口并重开 PNG 和 CSV，结束后自动清理。输出应与 independent.log 相同。

独立检查覆盖负值半灰阶及其两侧的六份 PNG，以及预设 0、2 在 275 个存储码和 24,576 个像素上的记录。两预设改变了 19,968 个像素。两份日志均从冻结提交的临时项目副本重新生成并与原验收 stdout 核对一致。
