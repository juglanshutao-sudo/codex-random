# P06 Clock Fold 独立普通评审

独立评审 /root/visual_first。目标是对 Org 时钟记录按本地日期核定实际工时、找出冲突分钟并追溯源行。冻结 eeb16b96b50ea8a6b18db794d6251d3d1054754d，直接从 git 冻结对象取出到 /tmp/d79-inputreview。Linux x86_64 / Python 3.12.14。独立复现 python /tmp/d79-inputreview/independent.py 06，日志 /tmp/d79-inputreview/P06.log。

Lord Howe 2024-04-07 的回拨只有 30 分钟。在共用时区 Australia/Lord_Howe 的 Org 文件中录入第 2 行 01:00–03:00，注明 2:30；第 4 行 01:50–02:10，注明 0:50；第 6 行 01:55–02:05，注明 0:10。第 8 行另加春季跳过的 2024-10-06 02:10。用 clock_fold.py 文件 --tz Australia/Lord_Howe --fold reject|earlier|later --format json 分别导出并重开。默认正确归出 150 分钟，提示 4、6 歧义及 8 不存在。全局 earlier 的 logged/contested/excess 为 240/50/90，later 为 180/20/30，正确指出各自哪一行的时长注记不符。另以标准输入 London 22:00 至次日 01:10，CSV 两天为 120/70；错误 IANA 名称退出 2。原套件 8/8。

工作流缺口（README 已写明限制）：当编辑查原件确认第 4 行的开始在第一次 01:50，第 6 行的开始在第二次 01:55，目前三个选项都无法保存这一审定并获得总表。人工核验应为 worked 150、logged 210、exclusive 100、contested 50、excess 60。clock_fold.py 的 instant/read_clocks 只接收整份文件共用的 fold。相比 Org/Timewarrior 逐条定位与修正的工作方式，这里可找到两行却不能完成本次交接。建议按源行和端点保存选择，继续标示未解决项，再次运行时验证选择仍对应同一记录。复验分别选择第 4 行 earlier、第 6 行 later，核对上述五项、三条重叠的时间段、最终 JSON 中两项解释；第 8 行仍报 nonexistent。
