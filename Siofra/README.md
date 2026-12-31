# Siofra：从下载到进游戏

不用装 UE5，也不用编译。

## 开始之前

- 64 位 Windows，显卡要支持 DirectX 12（着色器模型 6）
- 硬盘留出约 4 GB：压缩包 1.7 GB，解压后 1.9 GB，装好以后压缩包可以删掉
- 帧率只在 RTX 4080 SUPER 上量过，别的显卡能跑多少还不知道

## 进游戏

1. 打开[下载页](https://github.com/mantosu/ComputerGraphicsFinal/releases/tag/siofra-v1)，在 Assets 里点 `Siofra-Windows.zip`。不要下成旁边的 Source code，那里面只有代码。
2. 右键压缩包，选“全部解压缩”，解压到任意文件夹。不要在压缩包里直接双击运行。
3. 打开解压出来的 `Game\Windows` 文件夹，双击 `Siofra.exe`。

已经把仓库拉到本地的话，也可以解压到仓库的 `Siofra` 文件夹里，让 `Siofra\Game\Windows\Siofra.exe` 就位，再双击 `Siofra\Play.cmd`。

## 按键

| 按键 | 作用 |
|---|---|
| W A S D、鼠标 | 走路、转视角 |
| Shift（按住） | 跑 |
| 空格 | 翻滚 |
| 鼠标左键、右键 | 轻击、重击（按住右键蓄力） |
| Q 或鼠标中键 | 锁定敌人 |
| R | 喝药，可以边走边喝 |
| E | 点篝火、歇息、开门、坐升降梯、穿过雾门 |
| Esc | 退出 |

醒来以后先往前走，在篝火旁按 E 点火，再按一次 E 可以歇息。歇息会补满血和药，敌人也会重新出现；死了会从最近歇过的篝火醒来。

## 遇到问题

- **Windows 提示“已保护你的电脑”**：这个程序没有数字签名，所以可能会弹这个提示。确认是从上面的下载页拿到的，再点“更多信息”里的“仍要运行”。
- **提示缺少 VCRUNTIME 之类的文件**：运行 `Game\Windows\Engine\Extras\Redist\en-us\vc_redist.x64.exe`，装好再打开游戏。
- **太卡**：在 `Game\Windows` 文件夹的地址栏输入 `powershell` 回车，再运行下面这行，用小窗口玩：

  ```powershell
  .\Siofra.exe -windowed -ForceRes -ResX=1280 -ResY=720
  ```

- **想从头开始**：退出游戏，删掉 `Game\Windows\Siofra\Saved\SaveGames` 文件夹。
- **双击 `Play.cmd` 弹出英文提示**：游戏本体还没放对地方，看上面第三步下面那一段。

## 想改工程

需要 UE 5.6、Visual Studio 2022 的 C++ 生成工具，还要向 Xiaoyac 拷 `Content` 和 `SourceAssets` 两个文件夹。步骤和每个脚本的用途写在[开发日记](开发日记.md)里。借用的素材和署名在 [CREDITS.md](SourceAssets/CREDITS.md)。
