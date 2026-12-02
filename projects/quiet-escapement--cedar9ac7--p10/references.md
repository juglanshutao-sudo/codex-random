# 参照、取舍及来源

以下材料在 2026-12-02 实际打开，查阅原文或源码。作品的齿列、旋律、力度、时值、代码与所有音频均为这个项目生成；没有输入录音、SoundFont、参考作品的旋律或代码片段。

| 参照 | 实际查到的能力 | 在本作中如何对照 | 差距 |
|---|---|---|---|
| Bartosz Ciechanowski，《Mechanical Watch》，Power、Gears、Escapement 段 | 扭簧储能，经齿轮传递，叉瓦轮流锁住、释放擒纵轮；同一对啮合齿轮单位时间经过的齿数相同 | 用共同的齿步、相反的转向、跨幕连续的角相位，分开上弦与释放动作；左右爪交替出现 | 整数能量账及五个有销齿圈是一件虚构乐器，省略力矩、轴系和实际的摆轮反馈。 [查看原文](https://ciechanow.ski/mechanical-watch/) |
| SuperCollider，Klank 与 Pan2 帮助及其运行示例源码 | Klank 为独立共振频率设置振幅及衰减，改变激励能改变材质；双声道恒功率声像保持中置能量 | 托壳、簧梳与棘爪分别用不同的频率比例、衰减秒数和噪声激励；旋转相位及爪位决定声像，增加外壳反射 | 我们的系数为指数时间常数，文档的 ring time 为降 60 dB 所需时间。声像采用正弦/余弦律。 [Klank](https://doc.sccode.org/Classes/Klank.html) · [Pan2](https://doc.sccode.org/Classes/Pan2.html) |
| Perry R. Cook、Gary P. Scavone，The Synthesis ToolKit in C++，Plucked.cpp | setFrequency 将延迟与目标频率匹配；pluck 以受拨弦力度控制的滤波噪声填入延迟线 | V2 的受击模态能奏出音高，但两个能量的自由衰减完全相同。V3 重新推导圆形弦环，把储能联到激励及振幅损失，每次环行对相邻采样做对称平均 | 均匀的单弦数字模型，省略琴桥和弦组耦合。对照固定音高同一激励时储能如何改变尾音。 [STK 原始实现](https://raw.githubusercontent.com/thestk/stk/master/src/Plucked.cpp) |

## 使用与许可范围

项目没有重新分发上述参考的程序、文字、声音或图像。运行需要使用者提供 Python（PSF License）和 NumPy（BSD-3-Clause）。可选的播放、转码、响度测量使用系统 FFmpeg；仓库中没有 FFmpeg 二进制文件。代码、配置、试听及成品均为本批原创；随上级仓库的授权条件交付，本目录未另行指定许可证。
