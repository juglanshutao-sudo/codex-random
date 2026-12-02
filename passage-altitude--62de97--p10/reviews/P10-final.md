# P10 声景最终独立复验

批次 20261201-62de97，审查人 /root/close_av，未参与实现。项目取自冻结提交 ceaeb2d3ed05b1079e2f0b412a9144acfd26b992，全程输出到独立临时目录。在 Linux 上执行 python -B -m unittest -v，6 项通过。

P10-1 已关闭。重新制作 CSV，在第 3 行放入 1,20,30，用 --profile 读取返回 2，提示 profile line 3: expected two fields，未创建输出目录。坏数值和不递增里程也由回归覆盖。

P10-2 已关闭。用 --profile examples/shoulder.csv --seconds 12 --relief 35 --audition 1 3 生成的原作和试听 WAV 与提交成品逐字节相同。原作三个地标为第 65048、98122、172541 帧。另做地形 (0,0)、(500,200)、(500.0001,0)、(500.0002,220)、(500.0003,0)、(500.0004,240)、(1000,0)，参数 --seconds 5 --relief 40 --audition 2 3。报告有五个地标、四对相邻重叠，最短时间差为零。三个选定地标在原作同为 42998 帧；试听按 0、44100、88200 帧起音。以 wave 和 NumPy 读取，三段尾部均为零，绝对峰值 9120，均在 PCM16 表示范围内。运行 SDL_AUDIODRIVER=dummy ffplay -autoexit -nodisp 使六秒听辨片段实际经过虚拟播放路径，退出 0。未进行真人听辨测试。
