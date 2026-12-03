# P07 Gage Columns 独立终验

目标为对复杂水文时间序列作可逆归档、在发布前后识别逐观测修订。/root/visual_first；冻结 c2dcac7c310a914c64c9bc64015d61305e5d6269；逐文件从 Git 对象取出。Linux x86_64 / Python 3.12.14。

在同一行的观测值和 note 两栏均放大至 131071/131072/131073/140000 字符，声明合法 160000s。四个有 BOM 与 CRLF 的输入分别经过 export、verify、restore，字节全部相同。初评 131072 的隐式回读上限已纠正。

独立修订案例：XX/0007，2023-11-05 01:40 同壁钟、不同 EDT/EST，DD37 两行的记录次序在新版对调。EDT 值 09.00 保留，P→A 被单独记录为 qualifier，源行3→4；EST 10→10.0 原样记 value，A 保留，源行4→3。导出对照 CSV 精确保留时区和物理列号，未交叉配对。同项目 14 项测试通过。复现 python /tmp/d79-queue/cli-final.py 07 与冻结目录的 unittest。日志 /tmp/d79-queue/f07.log。
