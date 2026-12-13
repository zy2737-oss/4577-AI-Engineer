"""Render submission PDFs from their Markdown sources (requires reportlab)."""
from pathlib import Path
import re,html,textwrap
from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,Table,TableStyle,PageBreak,KeepTogether
from reportlab.lib.styles import getSampleStyleSheet,ParagraphStyle
from reportlab.lib import colors
from reportlab.graphics.shapes import Drawing,Rect,String,Line,Polygon
ROOT=Path(__file__).resolve().parents[1]
styles=getSampleStyleSheet()
styles.add(ParagraphStyle(name='Body',fontName='Helvetica',fontSize=10,leading=14,spaceAfter=7))
styles.add(ParagraphStyle(name='Cell',fontName='Helvetica',fontSize=8.3,leading=11,spaceAfter=0))
styles.add(ParagraphStyle(name='CodeSmall',fontName='Courier',fontSize=7.2,leading=10,spaceAfter=6))
for n in ['Heading1','Heading2','Heading3']:styles[n].textColor=colors.HexColor('#183c54');styles[n].keepWithNext=True
styles['Heading1'].fontSize=21;styles['Heading1'].leading=25
styles['Heading2'].fontSize=13;styles['Heading2'].leading=17

def fmt(s):
 s=html.escape(s)
 def link(m):
  label,url=m.groups()
  if not url.startswith('http'):
   url='https://github.com/zy2737-oss/4577-AI-Engineer/blob/main/'+str((ROOT/url).resolve().relative_to(ROOT.parent))
  return '<a color="#155e91" href="'+url+'">'+label+'</a>'
 s=re.sub(r'\[([^]]+)\]\(([^)]+)\)',link,s)
 s=re.sub(r'`([^`]+)`',r'<font name="Courier">\1</font>',s)
 s=re.sub(r'\*\*([^*]+)\*\*',r'<b>\1</b>',s)
 s=re.sub(r'(?<!\*)\*([^*]+)\*',r'<i>\1</i>',s)
 return s.replace('→',' &rarr; ').replace('−','-').replace('≤','&le;').replace('≥','&ge;')

def diagram():
 d=Drawing(492,190)
 labels=['Questions and report excerpts','Validated import + frozen settings','Three-model runner: cache / budget / resume','Saved responses + numeric normalization','Disagreements + sampled agreements','Anonymous source review + locked labels','Bounds, paired gap, cost + decision']
 for i,label in enumerate(labels):
  y=165-i*24
  d.add(Rect(25,y,325,20,rx=3,ry=3,fillColor=colors.HexColor('#eef4f7'),strokeColor=colors.HexColor('#527389')))
  d.add(String(187.5,y+6,label,textAnchor='middle',fontName='Helvetica',fontSize=9))
  if i<6:
   d.add(Line(187.5,y,187.5,y-4,strokeColor=colors.HexColor('#527389')))
 d.add(Line(350,55,375,55));d.add(Rect(375,29,113,50,fillColor=colors.HexColor('#eef4f7'),strokeColor=colors.HexColor('#527389')))
 d.add(String(431,59,'New candidate',textAnchor='middle',fontSize=9));d.add(String(431,43,'reuses references',textAnchor='middle',fontSize=9))
 return d

def build(name):
 lines=(ROOT/(name+'.md')).read_text().splitlines();story=[];i=0
 while i<len(lines):
  s=lines[i].strip();i+=1
  if not s or s=='---':continue
  if s=='<!-- pagebreak -->':story.append(PageBreak());continue
  if s.startswith('```'):
   lang=s[3:];buf=[]
   while i<len(lines) and not lines[i].startswith('```'):buf.append(lines[i]);i+=1
   i+=1
   if lang=='mermaid':story.append(diagram())
   else:
    for line in buf:
     for part in textwrap.wrap(line, width=90, replace_whitespace=False) or [' ']:story.append(Paragraph(html.escape(part).replace(' ','&#160;'),styles['CodeSmall']))
   continue
  if s.startswith('|'):
   rows=[s]
   while i<len(lines) and lines[i].strip().startswith('|'):rows.append(lines[i].strip());i+=1
   rows=[r for r in rows if not re.match(r'^\|[\s:|\-]+$',r)]
   cells=[[Paragraph(fmt(c.strip()),styles['Cell']) for c in r.strip('|').split('|')] for r in rows]
   cols=len(cells[0]);table=Table(cells,colWidths=[492/cols]*cols,repeatRows=1,hAlign='LEFT')
   table.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#e7eef3')),('VALIGN',(0,0),(-1,-1),'TOP'),('LINEBELOW',(0,0),(-1,-1),.3,colors.HexColor('#cbd5dc')),('TOPPADDING',(0,0),(-1,-1),5),('BOTTOMPADDING',(0,0),(-1,-1),5)]))
   story.extend([table,Spacer(1,10)]);continue
  if s.startswith('#'):
   level=len(s)-len(s.lstrip('#'));story.append(Paragraph(fmt(s[level:].strip()),styles['Heading'+str(min(level,3))]));continue
  buf=[s]
  while i<len(lines) and lines[i].strip() and not lines[i].startswith(('#','|','```','<!--','- ')) and not re.match(r'^\d+\. ',lines[i]):
   buf.append(lines[i].strip());i+=1
  story.append(Paragraph(fmt(' '.join(buf)),styles['Body']))
 def footer(c,d):
  c.setFont('Helvetica',8);c.setFillColor(colors.grey);c.drawString(60,28,'Relay | Capstone submission');c.drawRightString(552,28,str(d.page))
 SimpleDocTemplate(str(ROOT/(name+'.pdf')),pagesize=(612,792),leftMargin=60,rightMargin=60,topMargin=42,bottomMargin=45,title='Relay '+name.replace('-',' ').title()).build(story,onFirstPage=footer,onLaterPages=footer)
if __name__=='__main__':
 for name in ['product-brief','technical-appendix']:build(name)
