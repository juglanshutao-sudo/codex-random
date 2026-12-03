# 灯下少一色

承诺给观众一座夜班售票亭。第一幕售票员推开木门，第二幕两只手在票窗前交换一张票，第三幕售票员拉下末灯。观众选幕，移动三灯或前后两层纸偶，在影边上取一个点，看出哪盏灯被遮住，再保存有幕名和灯位的剧照。

最不确定的是单凭轮廓能否读出三个动作。先画三幅无标题单色剪影与三灯样张，固定输入留作独立评审。技术难点是不同物距的影边按透视位移、两层遮同灯时必须用并集。验收以独立光线与幕面的交点检验参数，以各通道遮挡值检验颜色，以前后景重叠检验并集。桌面与触屏均实际移动灯和景片、截取剧照及重开。

## 四个布局与动作方向

- **节目单折页。** 奶白纸、黑衬线、三列长页，每幕插画下有编辑区。易连续阅读，幕和灯容易分离。
- **暗场放映间。** 墨紫外壳围住全宽亮幕，三盏灯共用调光滑台，幕次采用同一条场记。首屏能直接开演；窄屏灯轨移到幕下。选用此方案，便于直接比较同一画面两侧影边。
- **彩色实验桌。** 白方格、RGB 接线端和俯视光路，拖三枚光源至屏幕。光具关系清楚，叙事姿态反而缩小。
- **印相联络表。** 银盐黑边、三张并排底片，挪动色版套准。可比对剧照，每张图的手部与票口却过小。

参考了 codex-designer 的 feat/codex-wish-native 固定提交 8485e3bc，阅读 SKILL、design-methodology、craft-patterns、delivery。主界面使用浅粉幕纸、墨紫黑壳和淡柠黄焦点色。中文使用本机宋体及黑体后备，数字使用等宽字。全部动作由用户驱动，不使用自动动画。手机保留大幕、分幕按钮和实体滑轨，键盘能完成所有调度。

## 实际参照，2026-12-03

- Exploratorium 的装置说明与操作段给出三灯、白幕和遮挡的关系。借用单红受遮呈青、交叠变暗的实验，按光路显式判断各灯是否可见。参考用真灯、物体和墙，可直接换物距；本作使用固定的分层深度和理想点光源。[Colored Shadows](https://www.exploratorium.edu/snacks/colored-shadows)
- Yale University Press 的完整版本书目说明 Albers 通过形片、折页和相邻色研究边界。取其方法，允许同一张票的墨色边缘贴住不同色的袖口，观察同色的情境变化。原书包含 150 张初版色版，本作仅提供三幕自绘组合。[Interaction of Color](https://yalebooks.yale.edu/book/9780300146936/interaction-of-color/)
- Reiniger 在 BFI 刊载的自述描述用黑纸剪出独立四肢、分层布景，在玻璃桌上逐格拍摄，Harvard Film Archive 的《阿赫迈德王子历险记》资料说明其多平面布置。取其轮廓和留白表达姿态的方式，为本作另画手腕、票齿、斜门与吊灯。原片具有完整运动表演，本作由观众调度三幅分镜。[Scissors Make Films](https://www.bfi.org.uk/sight-and-sound/features/scissors-make-films-lotte-reiniger-creating-her-magical-animations) · [Harvard Film Archive](https://harvardfilmarchive.org/programs/the-adventures-of-lotte-reiniger)
