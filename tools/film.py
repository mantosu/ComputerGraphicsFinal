"""Assemble 120 s of OpenGL animation and 60 s of experiments. Run from the project root."""
from PIL import Image,ImageDraw,ImageFont
import numpy as np, wave, subprocess as sp, csv
from pathlib import Path
Path('tmp').mkdir(exist_ok=True)
Path('output').mkdir(exist_ok=True)
def font(n,b=False):
    return ImageFont.truetype('C:/Windows/Fonts/msyh'+('bd' if b else '')+'.ttc',n)
def text(d,xy,line,n,col='#eef7ff',b=False):
    d.text(xy,line,font=font(n,b),fill=col,stroke_width=1,stroke_fill='#09132e')
def still(name):
    return Image.open('results/'+name+'.png').convert('RGB')
def mk_audio():
    sr=32000
    mix=np.zeros(sr*180,dtype=np.float32)
    def note(at,key,seconds,gain,soft=False):
        t=np.arange(min(int(seconds*sr),len(mix)-int(at*sr)))/sr
        omega=2*np.pi*440*2**((key-69)/12)*t
        env=(1-np.exp(-t*(1.3 if soft else 26)))*np.exp(-4*t/seconds)*np.minimum(1,(seconds-t)*4)
        mix[int(at*sr):int(at*sr)+len(t)]+=gain*env*(np.sin(omega)+.3*np.sin(2.002*omega)+.11*np.sin(3.01*omega))
    for k in range(45):
        chord=[[38,45,52,53,60],[34,41,50,53,57],[41,48,52,57,60],[36,43,50,55,64]][k%4]
        for i,key in enumerate(chord):
            note(4*k+.11*i,key,9,.15 if i==0 else .083,True)
        for i in range(4):
            note(4*k+i*.82,chord[[2,4,3,4][i]]+12,3.1,.053 if k%3!=2 else .032)
    for at in [32,55,78,82]:
        for i,key in enumerate([62,69,76,81,86]):note(at+.15*i,key,6,.115)
    mix[-sr*4:]*=np.linspace(1,0,sr*4)
    with wave.open('tmp/score.wav','wb') as f:
        f.setparams((1,2,sr,0,'NONE','NONE'))
        f.writeframes((np.clip(mix,-1,1)*28200).astype('<i2').tobytes())
mk_audio()
parts=[
(0,'星潮遗庭','计算机图形学   /   实时交互场景与渲染算法'),
(8,'地下星河','程序化星云与月光照亮遗迹，前方的星盘标出方向。'),
(14,'水面倒影','镜像相机绘制岸边景物，流动噪声扰动反射坐标。'),
(24,'第一座火坛','在交互模式下，靠近祭坛按 E 点火。本片用固定镜头重演。'),
(32,'灵火  1 / 3','火晶开始发光，石柱和水面出现暖色反光。'),
(40,'沿石桥向前','按 WASD 移动，按住鼠标右键环顾四周。'),
(47,'第二座火坛','换到侧上方，观察火焰、雾片和飘动的光点。'),
(55,'灵火  2 / 3','光栅模式用局部光源近似火光，路径追踪模式直接采样火晶表面。'),
(62,'最后一段石桥','第三座火坛在星盘左侧。三座火坛可以按任意顺序点亮。'),
(70,'第三座火坛','最后一枚火晶即将点亮。'),
(78,'灵火  3 / 3','噪声控制双翼逐渐显形，翼尖的起伏略晚于躯干。'),
(89,'星鳐掠过水面','双层翼膜、雾片与火星共享不透明场景的深度缓冲。'),
(99,'半透明翼膜','加权混合保留重叠的细纹。按 O 可切换到按物体排序的 Alpha 混合。'),
(110,'回望星庭','按 1 固定全景机位，按 G 切换路径追踪。')]
filters=[]
for i,(start,title,body) in enumerate(parts):
    end=parts[i+1][0] if i+1<len(parts) else 120
    for y,n,txt,color in [(581,34,title,'ffe1a1'),(635,23,body,'f5fbff')]:
        name='tmp/cap%d_%d.txt'%(i,n)
        Path(name).write_text(txt,encoding='utf8')
        filters.append("drawtext=fontfile='C\\:/Windows/Fonts/msyh.ttc':textfile="+name+":fontsize=%d:fontcolor=0x%s:borderw=2:bordercolor=0x07152f@0.85:x=56:y=%d:enable='gte(t,%s)*lt(t,%s)'"%(n,color,y,start,end))
metrics={row['image']:row for row in csv.DictReader(open('results/metrics.csv')) if row['reference']!='ppll'}
db=lambda k:float(metrics[k]['PSNR_dB'])
cards=[
('同一机位下的两种光照','raster','ref512','光栅化','路径追踪 · 512 spp','两张图都关闭了透明层。右图的火光可以通过石材反射到背光面。'),
('逐帧累积降低噪声','mis1','mis64','1 spp','64 spp','每帧为每个像素增加一个样本。移动相机或改变光源后，程序重新累积。'),
('面光源采样的收益','bsdf64','mis64','仅 BSDF  ·  %.2f dB'%db('bsdf64'),'NEE + MIS  ·  %.2f dB'%db('mis64'),'以独立的 512 spp 图像为参考，64 spp 时加入面光源采样后 PSNR 提高 %.2f dB。'%(db('mis64')-db('bsdf64'))),
('改变透明物体的绘制顺序','layer2','layer3','Alpha · 从远到近','Alpha · 反向提交','双翼在同一深度附近交叠，按物体中心排序会让局部颜色随顺序改变。'),
('加权混合对顺序更稳定','layer0','layer1','加权 OIT · 从远到近','加权 OIT · 反向提交',f"320 × 180 测试图的正反序均方差为 OIT {float(metrics['oit']['MSE']):.2g}，Alpha {float(metrics['alpha']['MSE']):.3g}。"),
('现场演示','ui','hero','Tab 打开对照面板','H 隐藏状态栏','苏文韬      李英杰      谢志乾      陈旻俊')]
for i,(heading,a,b,la,lb,line) in enumerate(cards):
    im=Image.new('RGB',(1280,720),'#07132b');d=ImageDraw.Draw(im)
    text(d,(50,43),'STAR TIDE    /    OPENGL                                      %02d   /   06'%(i+1),18,'#83e7eb',True)
    text(d,(48,91),heading,38,b=True)
    for x,img,caption in [(50,a,la),(656,b,lb)]:
        im.paste(still(img).resize((574,323)),(x,196))
        text(d,(x,535),caption,23,'#a8f5ef',True)
    text(d,(50,615),line,22)
    im.save(f'tmp/card{i}.png')
Path('tmp/steps.txt').write_text(''.join("file 'card%d.png'\nduration 10\n"%i for i in range(6))+"file 'card5.png'\n")
graph='[0:v]'+','.join(filters)+',setsar=1[v];[1:v]fps=24,format=yuv420p,setsar=1[lab];[v][lab]concat=n=2:v=1:a=0,fade=t=out:st=179:d=1[out]'
sp.run(['ffmpeg','-loglevel','error','-y','-i','tmp/tour.mp4','-f','concat','-safe','0','-i','tmp/steps.txt','-i','tmp/score.wav','-filter_complex',graph,'-map','[out]','-map','2:a','-t','180','-c:v','libopenh264','-b:v','5200k','-r','24','-pix_fmt','yuv420p','-c:a','aac','-movflags','+faststart','output/StarTide.mp4'],check=True)
