# V0 · 实测基线

目标是确认同一个库在消费者增加一个引用时，包级下限会移动。2026-12-02 在 Debian amd64 执行 `scripts/capture.sh evidence/v0`，分别编译仅用 compressBound 的共享对象以及增加 crc32_combine_gen 的对象。各自的 .commands、.dynsym、.verneed、.depends 是实际命令、符号、提供者与 dpkg 结果。packages.txt 记录环境，zlib.symbols 从安装包原样复制。

旧对象由 dpkg-shlibdeps 得到 zlib1g (>= 1:1.2.0)，新对象得到 zlib1g (>= 1:1.2.13.dfsg)。两个对象均出现 dpkg 关于临时安装路径的提示，退出成功。.gnu.version_r 提供的版本索引 2 和 3 均指向 libz.so.1。此时尚未验证自己的报告器，架构比较也尚未执行。
