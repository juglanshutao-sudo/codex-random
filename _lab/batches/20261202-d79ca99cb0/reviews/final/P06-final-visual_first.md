# P06 Clock Fold 独立终验

按源行和端点审定回拨时钟、输出可复算的冲突工时。/root/visual_first；冻结 5b85282de57d32145fd4a1fa0202e6745be1af12，Git 对象临时副本。Linux x86_64 / Python 3.12.14。

复用初评中的独立 Lord Howe 夜班输入，而非作者示例。choices 输出第4行开始的两个候选 3000/1200 秒、第6行 2400/600 秒。在 choices-2 JSON 分别选 earlier、later，重开得到 worked/logged/exclusive/contested/excess = 150/210/100/50/60，原始行 2/4/6 同时活动 600 秒。第4、6行分别留下生效端点，原第8行春季跳时仍报 nonexistent。将第6项置为 null 时，只计算已确认记录，logged=200。另在源文件头插一行，用原 choices 重放，以 2 和来源改变提示退出。13 个自带测试通过。

初评缺口已闭环，输出既记录选项又绑定原证据，旧审定不会套在改行后的文件上。复现 python /tmp/d79-queue/cli-final.py 06 及冻结目录中 python -B -m unittest discover -s tests -q。日志 /tmp/d79-queue/f06.log。
