# 夜班第三圈 · The Third Shift

一件可逐格观看、也能印成费纳奇镜的动画三联作。一封带红蜡印的信投入街边邮筒，落在戴制服的分拣鸽嘴里，最后被无人营业的窗口弹回。三张盘各有十二个姿势。观看时可以留意握信的手指、鸽喙的开合和窗口弹簧的伸缩。

## 放映

用 Python 3 在本目录执行下列命令，再打开 [本机放映页](http://127.0.0.1:8111)。放映页只读本目录，运行时无需外网或前端构建。

```sh
python -m http.server 8111 --bind 127.0.0.1
```

1. 选 **I Letterbox／投信**，按 **Play loop** 欣赏。画盘连续转，右侧镜窗在每次盘缘切缝经过顶点时取一帧，数字镜窗保留这次曝光，画面稳定。
2. 按 **1、2、3** 换盘。左右方向键各进退一格，会停住转盘。用镜窗旁的 **Jump to pose** 按动作、下方的帧号按编号，或直接点原盘上的图格，都能立即停在该姿势。空格在页面主体播放或暂停，焦点位于按钮时按空格执行该按钮。初始画面静止，切换后台会暂停。
3. 比较投信第 8 和 12 格、分拣第 7 与 10 格、窗口第 6 至 10 格，循着蜡印看三个动作如何相接。勾选 **Trace the seal**，虚线连起原画中可定位的蜡印，圆环圈出当前姿势的蜡印。信离开画面时圆环消失。读盘面 **RIM** 编号可在纸上找到同一格，每张印张列出三个关键动作。打开 [36 格联系表](editions/contact.svg) 可并排阅览。
4. 在 **Paper editions** 区打印当前章节，或下载三个独立文件。[投信](editions/plate-1.svg) · [分拣](editions/plate-2.svg) · [无人窗口](editions/plate-3.svg)

## 纸上放映

以 A4 实际尺寸（100%）印在硬挺哑面纸上，量出纸下方的 **50 mm** 校准线，再沿外圆裁出直径 **180 mm** 的圆盘。每条白色切缝宽 1.3 mm、自边缘切入约 8.3 mm，共十二条。中心的十字与直径 2.8 mm 圆环用来定位轴心，按实际轴径穿孔。盘应可绕轴自由转动。在均匀光线下，让印刷面朝向平面镜，眼睛从背面透过盘缘切缝看镜中的画面。从背面看逆时针转，动作顺序与数字放映一致。数字验证涵盖相位、镜向、尺寸和分页，本版未做实体印装或现场观影测试。

## 源文件与复验

- [原创分镜与矢量绘画](source/art.py) 保存 36 句节拍、指腕与信件的错时轨迹、鸽头颈喙各关节、百叶和弹簧的释放过程。
- [生成器](source/build.py) 输出印张、联系表和浏览器几何。十二个图格与切缝每隔 30° 排列，每格的水平镜向在转入固定镜窗后还原。网页里的原盘与镜窗共同引用同一份圆盘几何。
- [技术小样记录](evidence/v0.txt)、[实测结果](evidence/v1.txt)、[立项与参照](evidence/design.md)、[独立评审入口](reviews/README.md)。

前两条命令只依赖 Python 标准库。浏览器测试使用可执行的 Chromium、Python Playwright、Pillow、pypdf 和 PyMuPDF，会启动仅绑定回环地址的临时服务器。截图目录可换为仓库外的临时目录。

```sh
python tests/probe_v0.py
PYTHONDONTWRITEBYTECODE=1 python source/build.py
python -B tests/verify.py
python -B tests/check_picker.py
python -B tests/check_trail.py --images /tmp/night-post-proof
```

测试将完整印张反旋转，逐格对照直立联系表，另从 Chromium 捕获镜窗画素，比对每章的正向与反向候选；验证导出文件、A4 PDF 页面、换盘、播放暂停、双向环回与窄屏触控。审阅最终[桌面图](evidence/v3/desktop.png)、[手机图](evidence/v3/mobile.png)和[第二张盘的实际打印文件栅格图](evidence/v3/print-proof.png)。[版本、复现与其余限制](evidence/stages.md)。

原创代码采用 MIT 许可，图形、动画和文字采用 CC BY 4.0，署名为 Night Post / The Third Shift。历史藏品用作研究参照，作品中没有复制藏品图片。详见 [LICENSE](LICENSE)。

[独立终验与受审提交](reviews/accepted.md)
