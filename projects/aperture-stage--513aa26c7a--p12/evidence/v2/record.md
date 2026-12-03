# V2 · 镜像折边横向碰撞

针对独立评审 V1 中的 15 mm 宽、60 mm 跨距反例，原样运行其 probe-v1.py（修前 before.txt，修后 after.txt）。原装配无条件要求内收；修后同一工单能导出诊断，并在终端、摘要、装配页提示具体段号和首次相碰的板距，两侧折边附检查提示。碰撞、恰接触、留余量三种状态见 fold_spans。根号公式由半跨长度勾股反解。9 mm 跨距的小书和原港湾四跨均可完成理想闭合。五组 python verify.py 用例通过，输出 verification.txt。collision-assembly.svg 是反例真实导出页。尚未打印、量取或试胶，真实纸厚可使接触提前。
