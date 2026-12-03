# P08 独立复核 · V1

审查者 /root/p10，2026-12-03。对象 1ea6f6a5b190c170ac69a5f3384bfd19f7c30ee7，Python 3.12.14。核对项目目录与该 SHA 无差异后复制到临时目录。评估范围是离线样本时钟、报告和 ASCII 文件边界。

## 重要问题：合法的文本结束标志使整份报告无法产生

在复制品项目目录执行下列两条命令。示例原有七行有效 DAT。追加字节 0x1A 作为独占一行的文本结束标志后，第二条返回 2，stderr 为「输入错误：DAT:8 应有 4 列，读到 1」。

```sh
python -c "from pathlib import Path as P; P('/tmp/peer08-end.dat').write_bytes(P('examples/switch.dat').read_bytes()+bytes([26]))"
python -B clock.py examples/switch.cfg --dat /tmp/peer08-end.dat --format json
```

同一 CFG/DAT 交给 python-comtrade cf9ae797f47cce994c2930b3f7bc93849e3d088a 的 Comtrade.read，得到 7 点，末点 0.009000000000000001 秒。其 comtrade.py 的 ASCII reader 过滤 1991/1999 文本结束符。当前 clock.py 的 read_dat 直接把控制符交给 CSV 列宽核验。建议识别文件末尾的结束标志，保留真实物理行号；为附在最后字段、独占一行以及标志后仍存在数据分别制定并测试处理约定，防止静默忽略记录。[参照实现](https://github.com/dparrini/python-comtrade/blob/cf9ae797f47cce994c2930b3f7bc93849e3d088a/comtrade.py#L2257)

## 独立时钟计算

用三个采样段 (2000 Hz, #1)、(1500 Hz, #4)、(1250 Hz, #8)，首时刻 01/12/2026 23:59:59.999900、触发 02/12/2026 00:00:00.000300、TIMEMULT=2，按 1,2,5,6,3,8,6,9 读入样号。命令为 `python -B clock.py x.cfg --dat x.dat --format json`，测试脚本用 Fraction 累加七个独立间隔。完整八点应为 0、2000/3、4000/3、2000、2800、3600、4400、5200 微秒。报告每一行推定值均与各自样号相符，#9 无推定值。两处分界 0→2000/3、2000→2800 均准确，缺号区间 [[4,4],[7,7]]、跨日偏移 −400 微秒。 `python -B -m unittest discover -s tests -v` 八项通过。

深化方向：在各换段前后展示实际读到的见证行、来源行号或缺失状态，遇到重复边界样本能解释所选证据。现有 boundaries 只展示理想时刻，找实际偏差须人工对照全表。未用电网设备实录、非 ASCII DAT 或硬件时钟校验。
