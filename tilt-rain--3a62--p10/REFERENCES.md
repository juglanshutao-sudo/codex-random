# 查阅记录与作品范围

2026-12-02 实际打开以下三个来源。下表只描述所读页面的成品或接口；未获取馆藏声音，未运行 STK/Csound，也未作拟真度测量。

| 参照 | 可核查的能力 | 本作如何回应，仍有哪些区别 |
|---|---|---|
| [Duke University Musical Instrument Collections · Rain Stick / DHB 215](https://sites.duke.edu/dumic/instruments/percussion/central-and-south-america/rain-stick/) | 玻利维亚藏品为木、涂层及纱线，空筒内有多颗石子，转动或摇晃会令石子移动。页面也记述了内向针刺的制作传统。 | 取“翻转后石子仍在筒内”这一动作关系，用封闭两端、15 个内挡片与 72 粒砂构造虚拟乐器。挡片分布、音高、摩擦和停留时间均由作者设定，无实物尺寸或录音校准。 |
| [ChucK · STK Shakers](https://chuck.cs.princeton.edu/doc/reference/ugens-stk.html#Shakers) | PhISEM 以随机事件模拟多物体碰撞；公开控制含摇动力量、衰减、物体数、共振频率等。 | 参照“碰撞激发共振”的取向。此处由实际越过挡片的事件触发，把粒号、挡片和方向写入台账。ChucK 页面未提供这类逐粒位置的编辑接口。 |
| [Csound 7 · cabasa](https://csound.com/manual/opcodes/cabasa/) | 输入可指定颗粒数、阻尼和补充能量，文档说明随机性的影响，也给出演奏例子。 | 此处把音乐控制放在一条连续角度曲线上；每粒有静摩擦和驻留时间。取向和成品验收不同，未比较计算效率或音质优劣。 |

“Rain Vessels”以水滴击中不同共鸣容器为组织原则。本作的声音围绕同一根筒，砂粒能中途折返，端盖归响告诉听者一组砂粒何时走完路程。

原作动作谱、程序、碰撞数据、脉冲及全部音频由本项目生成，无第三方音样或配图。参考资料的文字、照片、示例代码保留其各自权利，未收入本分发。图谱优先采用运行系统的 Noto Sans CJK（SIL OFL 1.1）或 DejaVu Sans（Bitstream Vera / DejaVu 许可），文件中不附字体。Python 运行依赖 NumPy、SciPy（BSD-3-Clause）和 Pillow（MIT-CMU），FLAC 编解码由本机 FFmpeg 提供，其具体许可随构建选项而异。
