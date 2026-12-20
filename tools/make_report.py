from pathlib import Path
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER
from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import HexColor
root=Path(__file__).resolve().parents[1]
out=root/'output'/'pdf'/'StarTide_report.pdf'
pdfmetrics.registerFont(TTFont('MicrosoftYaHei','C:/Windows/Fonts/simhei.ttf'))
pdfmetrics.registerFont(TTFont('MicrosoftYaHei-Bold','C:/Windows/Fonts/simhei.ttf'))
styles=getSampleStyleSheet()
styles.add(ParagraphStyle(name='CNTitle',parent=styles['Title'],fontName='MicrosoftYaHei-Bold',fontSize=22,leading=30,alignment=TA_CENTER,textColor=HexColor('#102d56'),spaceAfter=18))
styles.add(ParagraphStyle(name='CNH1',parent=styles['Heading1'],fontName='MicrosoftYaHei-Bold',fontSize=15,leading=22,textColor=HexColor('#0b5b75'),spaceBefore=12,spaceAfter=7))
styles.add(ParagraphStyle(name='CNH2',parent=styles['Heading2'],fontName='MicrosoftYaHei-Bold',fontSize=11,leading=17,textColor=HexColor('#d27625'),spaceBefore=7,spaceAfter=4))
styles.add(ParagraphStyle(name='CNBody',parent=styles['BodyText'],fontName='MicrosoftYaHei',fontSize=9.2,leading=15,spaceAfter=6))
styles.add(ParagraphStyle(name='CNSmall',parent=styles['BodyText'],fontName='MicrosoftYaHei',fontSize=8,leading=12,textColor=HexColor('#3b4b5b')))
styles.add(ParagraphStyle(name='CNFoot',parent=styles['BodyText'],fontName='MicrosoftYaHei',fontSize=7,leading=10,textColor=HexColor('#607080')))
def P(x,style='CNBody'):
    return Paragraph(x.replace('&','&amp;').replace('<','&lt;').replace('>','&gt;').replace('\n','<br/>'),styles[style])
def footer(canvas,doc):
    canvas.saveState()
    canvas.setStrokeColor(HexColor('#b4d5dc'));canvas.line(20*mm,15*mm,190*mm,15*mm)
    canvas.setFont('MicrosoftYaHei',7);canvas.setFillColor(HexColor('#607080'))
    canvas.drawString(20*mm,10*mm,'星潮遗庭 / 计算机图形学期末大作业')
    canvas.drawRightString(190*mm,10*mm,str(doc.page));canvas.restoreState()
def table(rows,widths):
    t=Table([[P(str(c),'CNSmall') for c in r] for r in rows],colWidths=widths,repeatRows=1)
    t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),HexColor('#0b5b75')),('TEXTCOLOR',(0,0),(-1,0),colors.white),('VALIGN',(0,0),(-1,-1),'TOP'),('GRID',(0,0),(-1,-1),.3,HexColor('#b4c9d1')),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,HexColor('#f2f7f8')]),('LEFTPADDING',(0,0),(-1,-1),6),('RIGHTPADDING',(0,0),(-1,-1),6),('TOPPADDING',(0,0),(-1,-1),5),('BOTTOMPADDING',(0,0),(-1,-1),5)]))
    return t
story=[P('星潮遗庭','CNTitle'),P('实时交互幻想场景与自研渲染算法','CNH2'),Spacer(1,12),P('小组成员：陈旻俊 24325045　苏文韬 24325237　李英杰 24305033　谢志乾 24363103'),P('本报告记录原创地下幻想场景、GPU 路径追踪、顺序无关半透明渲染和交互演示的实现结果。'),PageBreak()]
for line in (root/'报告.md').read_text(encoding='utf-8').splitlines():
    if not line.strip() or line.startswith('# '): continue
    if line.startswith('## '): story.append(P(line[3:],'CNH1'));continue
    if line.startswith('### '): story.append(P(line[4:],'CNH2'));continue
    if line.startswith('|') or line.startswith('- '): continue
    story.append(P(line))
story += [P('关键操作','CNH2'),table([['操作','功能'],['W/A/S/D','平面漫游'],['Q/Z','升降'],['右键拖动','旋转视角'],['E','点燃附近灵火'],['G','切换路径追踪'],['O','切换加权 OIT'],['B','逐像素链表参考'],['Tab','渲染实验面板'],['F12','截图']],[45*mm,125*mm]),Spacer(1,8),P('实验指标','CNH2'),table([['方法','样本','单帧时间','PSNR'],['BSDF 采样','64 spp','16.05 ms','24.19 dB'],['NEE + MIS','64 spp','22.59 ms','27.80 dB'],['NEE + MIS','512 spp','24.84 ms','参考'],['BVH','三次测试','5.37 ms','与线性遍历像素一致'],['线性遍历','三次测试','122.58 ms','与 BVH 像素一致']],[45*mm,35*mm,45*mm,45*mm]),Spacer(1,8),P('验证说明：OpenGL 程序已在 Intel Iris Xe Graphics 上通过编译、交互和累积重置测试。UE5.5 工程骨架已写入，但本机未安装 Unreal Editor，未声称完成 UE5 编辑器内打包验证。','CNFoot')]
SimpleDocTemplate(str(out),pagesize=A4,rightMargin=20*mm,leftMargin=20*mm,topMargin=17*mm,bottomMargin=21*mm,title='星潮遗庭').build(story,onFirstPage=footer,onLaterPages=footer)
print(out)

