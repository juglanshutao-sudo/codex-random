# 样本出处

核查日期 2026-12-01。两个公开测试日志逐字节复制自 semuconsulting/pynmeagps，提交 f045f5abae47fc0c40157b1cb5bc27a281700156。原作 Steve Smith / semuadmin，按随附 BSD 3-Clause 原许可再分发。它们是上游公开的测试向量，真实接收机型号、采集过程及地面真值未获证实。

- [8 行混合语句原件](https://github.com/semuconsulting/pynmeagps/blob/f045f5abae47fc0c40157b1cb5bc27a281700156/tests/pygpsdata-nmea4sm.log)
- [57 行混合兼容性样本原件](https://github.com/semuconsulting/pynmeagps/blob/f045f5abae47fc0c40157b1cb5bc27a281700156/tests/pygpsdata-nmea4.log)
- [原版权与许可](https://github.com/semuconsulting/pynmeagps/blob/f045f5abae47fc0c40157b1cb5bc27a281700156/LICENSE)

midnight.nmea 由本项目手工构造，使用虚构点位与人造异常。生成它的脚本是 make_sample.py。没有采集个人轨迹。

ambiguity.nmea 同样是本项目公开的虚构反例，由 make_sample.py 确定性生成。时间和日期特意设计为可手算的三组歧义。
