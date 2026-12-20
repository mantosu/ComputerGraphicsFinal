import fs from 'node:fs/promises';
import { pathToFileURL } from 'node:url';
const { Presentation, PresentationFile } = await import(pathToFileURL('C:/Users/mrnobody/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/@oai/artifact-tool/dist/artifact_tool.mjs').href);
const root=process.cwd();
const out='output/StarTide_defense.pptx';
const pres=Presentation.create({slideSize:{width:1280,height:720}});
const navy='#07132b', cyan='#a8f5ef', gold='#ffe1a1', muted='#b7c7d9', orange='#f2a14c';
async function bytes(path){const b=await fs.readFile(path);return b.buffer.slice(b.byteOffset,b.byteOffset+b.byteLength)}
function box(slide,text,x,y,w,h,size,color=muted,bold=false){
 const sh=slide.shapes.add({geometry:'textbox',position:{left:x,top:y,width:w,height:h},fill:'none',line:{style:'solid',fill:'none',width:0}});
 sh.text=text;sh.text.style={fontSize:size+'pt',color,bold,fontFamily:'Arial',verticalAlignment:'middle'};
 return sh;
}
async function image(slide,path,x,y,w,h){
 slide.images.add({blob:await bytes(path),contentType:'image/png',alt:path,fit:'cover',position:{left:x,top:y,width:w,height:h}});
}
function base(slide,kicker,num,title,sub=''){
 slide.background.fill=navy;
 box(slide,'STAR TIDE   /   OPENGL',50,30,420,25,14,cyan,true);
 box(slide,String(num).padStart(2,'0')+'  /  06',1090,30,140,25,14,cyan,true);
 box(slide,title,50,72,1120,55,30,'#ffffff',true);
 if(sub)box(slide,sub,52,130,1130,30,15,muted,false);
}
const cover=pres.slides.add();cover.background.fill=navy;
await image(cover,'results/hero.png',520,0,760,720);
box(cover,'计算机图形学\n期末大作业',70,98,410,45,30,'#ffffff',true);
box(cover,'星潮遗庭',70,176,410,70,46,gold,true);
box(cover,'实时交互幻想场景与自研渲染算法',74,270,430,34,17,cyan);
box(cover,'陈旻俊 24325045   苏文韬 24325237\n李英杰 24305033   谢志乾 24363103',74,590,430,55,14,muted);
const s2=pres.slides.add();base(s2,'scene',2,'一座可漫游、可点火的地下星庭','原创场景共 42,064 个三角形，星鳐在三火全明后显形');
await image(s2,'results/view0.png',50,195,370,208);await image(s2,'results/view36.png',455,195,370,208);await image(s2,'results/view86.png',860,195,370,208);
box(s2,'揭幕镜头',50,424,370,30,17,gold,true);box(s2,'灵火 1 / 3',455,424,370,30,17,gold,true);box(s2,'星鳐现身',860,424,370,30,17,gold,true);
box(s2,'程序化星云与水面法线扰动',50,473,370,30,14,muted);box(s2,'E 点燃祭坛，状态不可重复触发',455,473,370,30,14,muted);box(s2,'双翼噪声溶解，透明层单独合成',860,473,370,30,14,muted);
box(s2,'WASD 漫游  ·  右键视角  ·  Tab 对照面板  ·  F12 截图',50,610,1000,28,16,cyan);
const s3=pres.slides.add();base(s3,'rendering',3,'路径追踪把火光带进背光面','GPU 计算着色器支持 BVH、GGX、面光源采样、MIS 和逐帧累积');
await image(s3,'results/raster.png',50,190,550,310);await image(s3,'results/ref512.png',680,190,550,310);
box(s3,'光栅化',50,520,250,28,18,gold,true);box(s3,'路径追踪 · 512 spp',680,520,300,28,18,gold,true);
box(s3,'共享同一份 OBJ 场景和材质',50,562,500,28,15,muted);box(s3,'固定机位参考图',680,562,400,28,15,muted);
box(s3,'64 spp 的 NEE + MIS：27.80 dB    |    BSDF：24.19 dB',50,625,900,28,17,cyan,true);
const s4=pres.slides.add();base(s4,'transparency',4,'加权 OIT 对绘制顺序更稳定','星鳐翼膜、雾片和粒子共享透明通道');
await image(s4,'results/layer0.png',50,190,550,310);await image(s4,'results/layer1.png',680,190,550,310);
box(s4,'加权 OIT · 从远到近',50,520,360,28,18,gold,true);box(s4,'加权 OIT · 反向提交',680,520,380,28,18,gold,true);
box(s4,'正反序 MSE = 1.63 × 10⁻⁷',50,568,450,28,16,cyan);box(s4,'按物体 Alpha：6.16 × 10⁻⁵',680,568,450,28,16,cyan);
box(s4,'按 B 切换逐像素链表参考。两次测试各写入 21,903 个节点，溢出 0。',50,625,1100,28,15,muted);
const s5=pres.slides.add();base(s5,'performance',5,'BVH 让求交成本下降约 22.8 倍','固定 320 × 180，Intel Iris Xe Graphics，三次测量');
box(s5,'BVH',150,220,250,45,32,cyan,true);box(s5,'5.37 ms',150,280,300,52,34,'#ffffff',true);
box(s5,'线性遍历',650,220,300,45,32,orange,true);box(s5,'122.58 ms',650,280,360,52,34,'#ffffff',true);
box(s5,'BVH 与线性遍历输出保持像素一致',150,380,800,32,18,muted);
box(s5,'方法',150,500,180,28,16,cyan,true);box(s5,'64 spp 时间',430,500,220,28,16,cyan,true);box(s5,'PSNR',800,500,160,28,16,cyan,true);
box(s5,'BSDF',150,545,180,28,18,'#ffffff');box(s5,'16.05 ms',430,545,220,28,18,'#ffffff');box(s5,'24.19 dB',800,545,160,28,18,'#ffffff');
box(s5,'NEE + MIS',150,590,180,28,18,'#ffffff');box(s5,'22.59 ms',430,590,220,28,18,'#ffffff');box(s5,'27.80 dB',800,590,160,28,18,'#ffffff');
const s6=pres.slides.add();base(s6,'handoff',6,'交付与现场演示','运行程序、打开面板、切换算法，所有效果来自同一份场景');
await image(s6,'results/ui.png',50,185,690,388);await image(s6,'results/hybrid16.png',790,185,440,247);
box(s6,'StarTide.exe',790,465,300,30,20,gold,true);box(s6,'路径追踪累积图',790,502,300,28,15,muted);
box(s6,'视频 180 秒  ·  报告 PDF  ·  UE5.5 工程骨架',50,620,900,28,18,cyan,true);
box(s6,'限制：本机未安装 Unreal Editor，UE5 工程未声称完成编辑器内打包验证',50,660,1100,22,11,'#ffbf9e');
const png=await pres.export({format:'webp',montage:true});await fs.writeFile('tmp/deck-montage.webp',new Uint8Array(await png.arrayBuffer()));
const pptx=await PresentationFile.exportPptx(pres);await pptx.save(out);console.log(out);

