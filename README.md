# 星潮遗庭

这是计算机图形学期末大作业的可运行交付目录。建议先运行根目录的 `StarTide.exe`。

## 运行

- `StarTide.exe`：打开交互场景
- `StarTide.exe --test`：隐藏窗口运行交互和累积重置测试
- `StarTide.exe --bench`：运行路径追踪、OIT、PPLL 和 BVH 基准测试
- `StarTide.exe --gallery`：生成 16、64、512 spp 样张

启动后按空格跳过开场。用 WASD、Q/Z 漫游，右键拖动视角，靠近祭坛后按 E 点火。按 Tab 打开渲染对照面板，G 切换路径追踪，O 切换加权 OIT，B 切换逐像素链表参考，F12 截图。

## 文件

`src` 和 `shaders` 是 OpenGL 自研渲染器，`assets` 是共用场景，`Unreal` 是 UE5.5 工程骨架，`results` 是实验输出，`output/StarTide_report.pdf` 是小组报告，`output/StarTide_defense.pptx` 是答辩演示文稿，`output/StarTide.mp4` 是演示视频。

## 已知限制

本机检测到 Intel Iris Xe Graphics，OpenGL 4.3 上下文、编译、交互、路径追踪累积、OIT、PPLL 和 BVH 测试均已通过。机器上没有 Unreal Editor，因此 `Unreal` 目录完成了源码和材质脚本，尚未在 UE5 编辑器内完成打包验证。打开 UE5.5 工程后，先运行 `Unreal/materials.py` 生成四个材质，再将 `Content/Data` 中的 OBJ/MTL 导入场景。

## Siofra

`Siofra` 是另一个用 UE 5.6 做的可玩关卡，不用装 UE 就能玩。怎么下载、怎么进游戏见 [Siofra/README.md](Siofra/README.md)。
