# P10 独立端到端审查 · P05 V1

冻结提交 bda85af380ef2cdb8fc21781c84e9264a04cca12。审查者 P10 未参与该项目实现。复制冻结树至 /tmp/p10-research，所有试验只改临时输入。

运行 `python -m unittest discover -s tests -q`，7 项通过。分别运行 `python plate_key.py demo/contact.csv demo/scans` 和带 `--format csv` 的命令，输出与 evidence 内对应报告经 cmp 完全相同。阅读了文件分类、候选守恒、重扫规则与报告写出。带单个回车的文件名在当前 Python 上仍被 CSV 正确引用，重新读取得 8、8、8 列。

**应修复的互操作错误。** POSIX 文件系统允许旧扫描盘保留原始字节文件名。新建 CSV 内容 roll,frame 和 R,1，在独立扫描目录中执行 `open(os.fsencode(scans)+b'/bad\xff.tif','wb').write(b'x')` 后，以 subprocess 捕获 CLI 的 stdout，再执行 `json.loads(result.stdout)`。程序退出 0，stderr 为空，但字节 628 为原始 0xff；读取器报 UnicodeDecodeError。此时 JSON 文件不可作为 UTF-8 交换。请在 JSON、CSV 路径写出中选择可逆字节表示或明确拒绝并返回输入错误，保住其余正常 Unicode 路径的可读性。样本流程通过，此情形阻碍通用交接盘处理。未在 Windows 重跑。
