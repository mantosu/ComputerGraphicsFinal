# 借用的模型和署名

双头龙 Aldreth 由下面两个模型拼成，许可都是 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)，使用时必须署名，并说明做过改动。报告和片尾也要写上这两条。

| 用在哪里 | 模型 | 作者 | 出处 |
|---|---|---|---|
| 两颗头和两条脖子 | elder dragon (ready for 3D print) free download | eon | https://sketchfab.com/3d-models/elder-dragon-ready-for-3d-print-free-download-7e8d9fca2e8b4f35aa494d86a48d2e7c |
| 身体 | Hell Drake | Byuuru（文件里记录的名字是 shammann） | https://sketchfab.com/3d-models/hell-drake-c8505007238d44bcb575c7763307a570 |

下载日期：2026 年 12 月 23 日。

我们做的改动（代码在 `Scripts/twin_mesh.py`）：

- Hell Drake：去掉原来的头、牙齿和背上的细骨刺，封住颈口；身体加胖、加宽，尾巴弯向一侧；网格细分并加上风化的起伏；保留原作者的法线贴图，不用原来的颜色贴图。
- elder dragon：用了两次，脖子拉长，弯成一醒一睡两个姿势，根部贴进肩膀。
- 背上和肩上的角、眼睛的光、星雾，以及石质和星空的材质，是我们自己做的。

## 祖灵（复刻《艾尔登法环》的鹿）

| 用在哪里 | 模型 | 作者 | 许可 | 出处 |
|---|---|---|---|---|
| 鹿的外形和贴图 | Shadow Stag - Bone-Antlered Dark Fantasy | Pigcraft | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | https://sketchfab.com/3d-models/shadow-stag-bone-antlered-dark-fantasy-607bb5705fcd431bb09faec790fa4692 |

下载日期：2026 年 12 月 27 日，文件在 `SourceAssets/ShadowStag`。作者注明这个模型是用 AI 辅助生成的，报告里要一并写明。改动写在下面。

鹿的骨骼和动画用 ANIMAL VARIETY PACK 里的雄鹿（Deer Stag），作者 PROTOFACTOR INC，Fab 标准许可证，不是 CC 授权：https://www.fab.com/listings/2dd7964c-a601-4264-a53d-465dcae1644c 。2026 年 12 月 28 日从 Epic 启动器免费领取，文件在 `Content/AnimalVarietyPack`。页面标明不允许用于 AI。

我们对两份素材做的改动：Shadow Stag 从 193 万个三角面减到 26 万，按它自己的体形放了 28 个关节，蒙皮从雄鹿变形后抄过去再抹匀；雄鹿的动作改过腿的比例和蹄子的落点，嘴的开合没有用。身子按祖灵的比例加宽，肩背抬高，腿加粗；原来的角切掉了，换成我们照《艾尔登法环》画面做的角和脖子上的小角；垂下来的长毛和角上的光也是我们加的，毛皮的颜色调暗了。低头呼吸和昂首鸣叫两段是在它原有的站立动作上改脖子做出来的。做法在 `Scripts/stag_rig.py`、`Scripts/stag_hair.py` 和 `Scripts/stag_antlers.py`，成品是 `SourceAssets/ShadowStag/rig/SK_AncestorStag.glb`。

来访者（登场片里披斗篷的人）的腿和走路、站立动作取自 Unreal Engine 5.6 自带模板里的人体模型 Manny，作者 Epic Games，随引擎附带，许可以 Unreal Engine 最终用户许可协议为准，文件在 `Content/Characters/Mannequins`。我们只用了腰以下的部分，把步幅从 112.5 厘米缩到 66 厘米，让每一步正好对上人走过的距离。斗篷、兜帽和佩剑是代码生成的，斗篷的摆动由我们写的布料模拟算出来，再存成骨骼动画。做法在 `Scripts/visitor_rig.py`，成品是 `SourceAssets/Visitor/SK_Visitor.glb`。

登场片里的石板路、雾门和沼泽照《艾尔登法环》的实录画面复刻，鹿角头骨、洞口、路面的模型和雾、火的材质由我们自己写代码生成，没有用游戏里的文件，也没有用游戏原声。

登场片里的风声、火声、蒸汽声和低沉的撞击声是真实录音，取自 Unreal Engine 5.6 自带的 Starter Content，作者 Epic Games，随引擎附带，许可以 Unreal Engine 最终用户许可协议为准，原文件在引擎目录的 `Samples/StarterContent` 里，取出来的副本在 `SourceAssets/EngineSounds`。沼泽水面轻轻拍岸的声音和洞顶的滴水由代码算出来。做法在 `Scripts/engine_sounds.py` 和 `Scripts/ancestor_sound.py`。

登场片的配乐、鹿鸣、脚步和踩水，2026 年 12 月 29 日下载，文件在 `SourceAssets/RecordedSounds`，片尾和报告里都要写上：

| 用在哪里 | 录音 | 作者 | 许可 | 出处 |
|---|---|---|---|---|
| 配乐 | Shadows and Dust | Scott Buckley | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | https://www.scottbuckley.com.au/library/shadows-and-dust/ |
| 鹿鸣 | Elk Bugle One、Elk Bugle Two，黄石公园的公鹿 | NPS / Neal Herbert | 公有领域，要求注明 National Park Service | https://www.nps.gov/yell/learn/photosmultimedia/sounds-elk.htm |
| 石板路和雾门里的脚步 | Hiking Boot Footsteps on Stone | Fission9 | [CC0](https://creativecommons.org/publicdomain/zero/1.0/) | https://freesound.org/people/Fission9/sounds/521590/ |
| 雾门里的脚步和回声 | Walking in a stone tunnel (Linea Cadorna artillery positions in Brezzo di Bedero - Italy) | IlMotografo | CC0 | https://freesound.org/people/IlMotografo/sounds/679103/ |
| 来访者踩水 | wet footsteps | Bia12 | CC0 | https://freesound.org/people/Bia12/sounds/583756/ |
| 鹿踩水（录的是马），来访者踩水时垫底 | R13-24-Horse in Water Then Land | craigsmith | CC0 | https://freesound.org/people/craigsmith/sounds/479696/ |

主角死亡、出现 YOU DIED 时的音效由组员提供，12 月 31 日加入，文件是 `SourceAssets/RecordedSounds/given/death.mp4`，只调了音量。升降梯下去以后的背景音乐也由组员提供，同一天加入，文件是同一文件夹里的 `below.mp4`，整段循环，只调了音量。击杀敌人时的音效也由组员提供，1 月 1 日加入，文件是 `kill.mp4`，只调了音量；敌人韧性被打空、倒下时的 `stagger.mp4` 和点亮篝火时的 `kindle.mp4` 也一样。山洞里的流水声 `cavewater.mp4` 切成小段重新拼成 40 秒的循环；处决时刺入的 `thrust.mp4` 和拔出的 `pullout.mp4` 去掉了开头 0.27 秒，这两个文件目前是同一段录音。战斗音乐也由组员提供，1 月 1 日加入：负碑者剩一半血以前用 `stage1.mp4`，之后用 `stage2.mp4`，跟其他敌人打的时候用 `skirmish.mp4`，守碑者暂时也用这段。三段都是循环播放，只调了音量、去掉了首尾和中间太长的静音。以上各段的原作者、出处和许可还没有记录，需要补上。

配乐要求的署名格式：'Shadows and Dust' by Scott Buckley - released under CC-BY 4.0. www.scottbuckley.com.au

我们做的改动：配乐只用了 5 分 23.8 秒之后的一分钟，中间没有剪接，只调了音量，首尾加了淡入淡出；鹿鸣放慢 1.9 倍，叠了一层低八度的，再垫上另一段鹿鸣里最低沉的部分，加了山洞的回声；脚步和踩水切成一步一步，按画面里落脚的时刻重新排，稍微放慢；马蹚水的录音去掉了底噪，配鹿的时候放慢 1.5 到 1.8 倍。做法在 `Scripts/recordings.py` 和 `Scripts/ancestor_sound.py`。

## 主角的战斗动作

主角的轻击、重击、跑动攻击、翻滚、后跳、受击、倒地、跪下起身、站立和行走，取自 [Mixamo](https://www.mixamo.com)（Adobe）的动作捕捉素材，2026 年 12 月 31 日下载，文件在 `SourceAssets/Mixamo`。使用条款以 Mixamo 网站为准。

我们做的改动：只用骨骼动作，没有用它的人物模型；按主角的骨架重新对位，剪出要用的片段，调整快慢和前进距离，首尾接到同一个站姿。处决、喝药、推门、拾取和被击倒仍是我们自己写的动作。做法在 `Scripts/mixamo.py` 和 `Scripts/fight_mocap.py`。

---

其余贴图和岩石、植物扫描来自 Poly Haven（CC0），下载脚本是 `Scripts/fetch_polyhaven.ps1`。
