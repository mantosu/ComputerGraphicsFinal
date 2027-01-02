# 星潮遗庭

这是计算机图形学期末大作业的可运行交付目录。建议先运行根目录的 `StarTide.exe`。

## 运行

- `StarTide.exe`：打开交互场景
- `StarTide.exe --test`：隐藏窗口运行交互和累积重置测试
- `StarTide.exe --bench`：运行路径追踪、OIT、PPLL 和 BVH 基准测试
- `StarTide.exe --gallery`：生成 16、64、512 spp 样张

启动后按空格跳过开场。用 WASD、Q/Z 漫游，右键拖动视角，靠近祭坛后按 E 点火。按 Tab 打开渲染对照面板，G 切换路径追踪，O 切换加权 OIT，B 切换逐像素链表参考，F12 截图。

## 演示与调试

按 F1 查看帮助，F11 切换全屏，H 隐藏状态提示。按住 Shift 加速移动。按 R 重置，F 启动自动巡游，空格返回漫游。

沿石桥靠近任意未点燃的祭坛按 E。第一盏开启桥面光纹与水波，第二盏激活星尘和光环，第三盏升起光柱并播放约 9 秒的星鳐召唤镜头。空格可跳过镜头。按 1 或 2 可直接进入三火点亮后的全景或特写，按 P 恢复动画。

- 漫游时按 V 开关分屏，按住鼠标左键拖动中央分界线。F2 面板可选光栅与路径追踪、Alpha 与加权 OIT、加权 OIT 与 PPLL、MIS 关闭与开启。G、O、B 会返回单视图。
- 涉及路径追踪的对比共用光追分辨率并冻结动画。用 Tab 选择 320、480 或 640 像素宽度。保持镜头静止可累积样本。透明对比可配合 Tab 的反转绘制顺序选项。
- F2 显示帧时间、场景 GPU 用时、几何统计、PPLL 缓冲区分配量和采样数。可切换法线、反照率、深度、透明层数或 BVH 包围盒，选择正常恢复。关闭面板保留所选视图。
- F12 保存到 results/shot编号.png，截图在绘制界面前完成，不含面板、分隔线及 BVH 线框。

## 文件

`src` 和 `shaders` 是 OpenGL 自研渲染器，`assets` 是共用场景，`Unreal` 是 UE5.5 工程骨架，`results` 是实验输出，`output/StarTide_report.pdf` 是小组报告，`output/StarTide_defense.pptx` 是答辩演示文稿，`output/StarTide.mp4` 是演示视频。

## 已知限制

本机检测到 Intel Iris Xe Graphics，OpenGL 4.3 上下文、编译、交互、路径追踪累积、OIT、PPLL 和 BVH 测试均已通过。机器上没有 Unreal Editor，因此 `Unreal` 目录完成了源码和材质脚本，尚未在 UE5 编辑器内完成打包验证。打开 UE5.5 工程后，先运行 `Unreal/materials.py` 生成四个材质，再将 `Content/Data` 中的 OBJ/MTL 导入场景。

## Siofra

`Siofra` 是另一个用 UE 5.6 做的可玩关卡，不用装 UE 就能玩。怎么下载、怎么进游戏见 [Siofra/README.md](Siofra/README.md)。
