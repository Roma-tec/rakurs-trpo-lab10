from pathlib import Path
import argparse, io, re, subprocess, xml.etree.ElementTree as ET
from html import escape
import fitz
from reportlab.pdfgen import canvas
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from itertools import zip_longest

ROOT=Path(__file__).resolve().parents[2]
REPORTS=ROOT/'reports'
TEMP=ROOT/'tools/report/build'
for key,ff in [('Book','DejaVuSans'),('Bold','DejaVuSans-Bold'),('Italic','DejaVuSans-Oblique'),('BoldItalic','DejaVuSans-BoldOblique'),('Mono','DejaVuSansMono')]:
    pdfmetrics.registerFont(TTFont(key,'/usr/share/fonts/truetype/dejavu/'+ff+'.ttf'))
pdfmetrics.registerFontFamily('Book',normal='Book',bold='Bold',italic='Italic',boldItalic='BoldItalic')
COL=colors.HexColor
INK=COL('#122B2E'); SUB=COL('#4B5968'); ACCENT=COL('#146B68'); LINE=COL('#DADCE6')
P={'normal':ParagraphStyle('normal',fontName='Book',fontSize=9.7,leading=14.1,textColor=INK,spaceAfter=6),
   'cell':ParagraphStyle('cell',fontName='Book',fontSize=8.2,leading=11.2,textColor=INK,splitLongWords=True),
   'headcell':ParagraphStyle('headcell',fontName='Bold',fontSize=8.2,leading=11.2,textColor=INK,splitLongWords=True)}
for n in range(1,7):
    P[f'h{n}']=ParagraphStyle(f'h{n}',fontName='Bold',fontSize={1:19,2:14,3:11}.get(n,10),leading={1:24,2:18,3:15}.get(n,13),spaceBefore=9,spaceAfter=7,textColor=INK,keepWithNext=True)

def xml(s):return escape(s,quote=True)
def slug(s):return re.sub(r'[^A-Za-z0-9._-]+','_',str(s))
def inlines(seq):
    words=[]
    for a in seq:
        t=a.get('t');v=a.get('c',None)
        if t=='Str': words.append(xml(v))
        elif t in ('Space','SoftBreak'): words.append(' ')
        elif t=='LineBreak': words.append('<br/>')
        elif t in ('Strong','Emph','Strikeout','Superscript','Subscript'):
            tag={'Strong':'b','Emph':'i','Strikeout':'strike','Superscript':'super','Subscript':'sub'}[t]
            words.append('<'+tag+'>'+inlines(v)+'</'+tag+'>')
        elif t=='Quoted': words.append('«'+inlines(v[1])+'»')
        elif t in ('Code','Math'):words.append('<font name="Mono">'+xml(v[1])+'</font>')
        elif t in ('Link','Image'):
            label=inlines(v[1])
            uri=v[2][0]
            if t=='Link' and re.match(r'^https?://',uri):
                words.append('<link color="#146B68" href="'+xml(uri)+'">'+label+'</link>')
            else:words.append(label)
        elif t=='Span':words.append(inlines(v[1]))
        elif t=='Cite':words.append(inlines(v[1]))
        elif t=='RawInline':words.append(xml(v[1]))
        elif t=='Note':continue
        else:words.append(xml(str(v or '')))
    return ''.join(words)
def rowtext(row,h=False):
    return [Paragraph('<br/>'.join(plain(x) for x in cell[4]) or ' ',P['headcell' if h else 'cell']) for cell in row[1]]
def plain(a):
    t=a.get('t');v=a.get('c',[])
    return inlines(v if t in ('Para','Plain') else v[2]) if t in ('Para','Plain','Header') else xml(str(v))
def blocks(seq):
    out=[]
    for a in seq:
        t=a.get('t');v=a.get('c',[])
        if t in ('Para','Plain'):out.append(Paragraph(inlines(v) or ' ',P['normal']))
        elif t=='Header':out.append(Paragraph(inlines(v[2]) or ' ',P['h'+str(min(v[0],6))]))
        elif t=='HorizontalRule':out.append(Spacer(1,10))
        elif t in ('BulletList','OrderedList'):
            for i,arr in enumerate(v if t=='BulletList' else v[1],1):
                for j,q in enumerate(arr):
                    if q.get('t') in ('Para','Plain'):
                        out.append(Paragraph((('• ' if t=='BulletList' else f'{i}. ') if j==0 else '    ')+plain(q),P['normal']))
                    else:out.extend(blocks([q]))
        elif t=='CodeBlock':
            p=ParagraphStyle('code',parent=P['normal'],fontName='Mono',fontSize=8,leading=11,backColor=COL('#F0F0F6'),borderPadding=5)
            out.append(Paragraph('<br/>'.join(xml(l).replace(' ','&nbsp;') for l in v[1].splitlines()) or ' ',p))
        elif t in ('BlockQuote','Div'):out.extend(blocks(v if t=='BlockQuote' else v[1]))
        elif t=='Table':
            _,_,spec,thead,tbodies,tfoot=v
            hdr=thead[1]
            body=[r for b in tbodies for r in b[2]+b[3]]+tfoot[1]
            rows=[rowtext(r,True) for r in hdr]+[rowtext(r) for r in body]
            n=len(spec)
            if not rows or n<1:continue
            if any(len(r)!=n for r in rows):
                out.extend(Paragraph(' · '.join(cell.text for cell in r),P['normal']) for r in rows);continue
            lens=[max((len(row[i].text) for row in rows),default=1) for i in range(n)]
            wts=[max(2,min(9,j**.48)) for j in lens]
            table=Table(rows,colWidths=[494*q/sum(wts) for q in wts],repeatRows=len(hdr),hAlign='LEFT',splitInRow=1)
            table.setStyle(TableStyle([('VALIGN',(0,0),(-1,-1),'TOP'),('BACKGROUND',(0,0),(-1,max(len(hdr)-1,0)),COL('#EAE7FB')),('ROWBACKGROUNDS',(0,len(hdr)),(-1,-1),[COL('#FFFFFF'),COL('#F7F7FA')]),('GRID',(0,0),(-1,-1),0.38,LINE),('TOPPADDING',(0,0),(-1,-1),6),('BOTTOMPADDING',(0,0),(-1,-1),6)]))
            out.extend((table,Spacer(1,9)))
        else:
            raise ValueError(f'Unsupported Markdown block {t}')
    return out

def md_to_pdf(src):
    import json
    res=subprocess.run(['pandoc','-f','markdown','-t','json',str(src)],capture_output=True,check=True)
    ast=json.loads(res.stdout)
    b=blocks(ast['blocks'])
    stream=io.BytesIO()
    SimpleDocTemplate(stream,pagesize=A4,leftMargin=48,rightMargin=48,topMargin=60,bottomMargin=40,allowSplitting=1,title='Ракурс · ТРПО №10',author='').build(b)
    return fitz.open('pdf',stream.getvalue())

def svg_to_pdf(p, no_cache=False):
    p=Path(p).resolve()
    src=p.read_bytes()
    elem=ET.fromstring(src)
    if elem.tag.split('}')[-1]!='svg':raise ValueError(f'Not SVG: {p}')
    for node in elem.iter():
        if node.tag.rsplit('}',1)[-1] in ('image','script','foreignObject'):
            raise ValueError(f'Raster or unsupported content in vector exhibit: {p}: {node.tag}')
        for k,v in node.attrib.items():
            local=k.rsplit('}',1)[-1]
            if local=='href' and not v.startswith('#') and node.tag.rsplit('}',1)[-1] in ('use','image'):
                raise ValueError(f'External artwork reference: {p}')
    import hashlib
    dst=TEMP/(slug(p.stem)+'-'+hashlib.sha256(src).hexdigest()[:14]+'.pdf')
    if not dst.exists() or no_cache:
        r=subprocess.run(['inkscape',str(p),'--export-type=pdf','--export-filename='+str(dst),'--export-area-page'],capture_output=True,text=True,check=True)
    doc=fitz.open(dst)
    if len(doc)!=1 or doc[0].get_images(full=True):raise ValueError(f'Bad source PDF: {p}')
    if not doc[0].get_drawings() and not doc[0].get_text():raise ValueError(f'Empty SVG rendering: {p}')
    return doc

def frame(c,w,h,title,kicker):
    c.setFillColor(COL('#FFFFFF'));c.rect(0,0,w,h,fill=1,stroke=0)
    c.setFillColor(ACCENT);c.setFont('Bold',9);c.drawString(35,h-28,kicker)
    c.setFillColor(INK);c.setFont('Bold',16);c.drawString(35,h-48,title)
    c.setStrokeColor(LINE);c.line(35,42,w-35,42);c.line(35,h-58,w-35,h-58)
    c.setFont('Book',8);c.setFillColor(SUB);c.drawString(35,26,'Ракурс  /  ТРПО №10  /  Редактор видео')

def exhibit(title,items,kicker='МАТЕРИАЛЫ ПРОЕКТА',wide=True,compact=False):
    dim=landscape(A4) if wide else A4
    w,h=dim; b=io.BytesIO();c=canvas.Canvas(b,pagesize=dim);frame(c,w,h,title,kicker)
    cols=2 if len(items)>=2 and wide else 1
    rows=(len(items)+cols-1)//cols
    cell_w=(w-85)/cols;cell_h=(h-119)/rows
    for i,(_,label) in enumerate(items):
        x=35+(i%cols)*(cell_w+15);y=h-82-(i//cols)*cell_h
        c.setFillColor(INK);c.setFont('Bold',9);c.drawString(x,y,label)
    c.showPage();c.save()
    d=fitz.open('pdf',b.getvalue());p=d[0]
    for i,(src,_) in enumerate(items):
        x=35+(i%cols)*(cell_w+15);y=86+(i//cols)*cell_h
        with svg_to_pdf(src) as v:
            p.show_pdf_page(fitz.Rect(x,y,x+cell_w,y+cell_h-23),v,0,keep_proportion=True)
    return d

def map_a4(src):
    d=fitz.open()
    w,h=landscape(A4)
    page=d.new_page(width=w,height=h)
    with svg_to_pdf(src) as v:
        page.show_pdf_page(fitz.Rect(0,0,w,h),v,0,keep_proportion=True)
    return d

def front(title,subtitle,private=False):
    w,h=A4; b=io.BytesIO();c=canvas.Canvas(b,pagesize=A4)
    c.setFillColor(INK);c.rect(0,0,w,h,fill=1,stroke=0)
    c.setFillColor(COL('#ADEDCC'));c.setFont('Bold',14);c.drawString(49,h-100,'ТРПО  /  ЛАБОРАТОРНАЯ РАБОТА №10')
    c.setFillColor(COL('#FFFFFF'));c.setFont('Bold',65);c.drawString(42,h-205,'РАКУРС')
    c.setFont('Bold',23);c.drawString(49,h-255,title)
    c.setFont('Book',12);c.drawString(49,h-285,subtitle)
    c.setStrokeColor(COL('#ADEDCC'));c.setLineWidth(4);c.line(50,h-335,178,h-335)
    c.setStrokeColor(COL('#537C72'));c.setLineWidth(1)
    for i in range(4):c.rect(48+i*26,h-580-i*20,390-i*20,170+i*25,stroke=1,fill=0)
    c.setFillColor(COL('#FFFFFF'));c.setFont('Book',13)
    c.drawString(49,120,private or 'ФИО _______________________   Группа __________')
    c.drawString(49,90,'Вариант 2 · редактор видео')
    c.showPage();c.save()
    return fitz.open('pdf',b.getvalue())

def append(dst,src,bookmarks,title,level=1):
    bookmarks.append([level,title,len(dst)+1])
    dst.insert_pdf(src,links=True)
    src.close()

def save(dst,p,bookmarks,public=True):
    dst.set_toc(bookmarks)
    dst.set_metadata({'title':p.stem,'subject':'ТРПО №10: Ракурс, вариант 2','author':'','keywords':'ТРПО, Ракурс'})
    dst.save(p,garbage=4,deflate=True)
    dst.close()
    with fitz.open(p) as d:
        assert len(d)>0
        text=''.join(page.get_text() for page in d)
        assert not any(page.get_images(full=True) for page in d)
        assert 'РАКУРС' in text or 'Ракурс' in text
        assert (re.search(r'ИКТС[-‑]\d{4}',text) is None)==public
        print(p.name,len(d),p.stat().st_size,len(text),sep=' | ',flush=True)

def find_pairs(manifest,key):
    return [(ROOT/p,caption) for p,caption in manifest.get(key,[])]

def build(manifest, private=False):
    REPORTS.mkdir(exist_ok=True,parents=True);TEMP.mkdir(exist_ok=True,parents=True)
    final=fitz.open();toc=[]
    append(final,front('Отчёт по лабораторной работе','Проектирование интерфейса и прототипа',private),toc,'Титульный лист')
    for p,label in find_pairs(manifest,'docs'):
        append(final,md_to_pdf(p),toc,label)
    for key,title in [('mood','Moodboard'),('kits','UI-kit'),('wire','Черновые макеты'),('light','Светлые экраны'),('dark','Тёмные экраны'),('diagrams','Диаграммы')]:
        pairs=find_pairs(manifest,key)
        if not pairs:continue
        if key=='dark':
            chosen=[q for q in pairs if q[0].stem.startswith('S04_')]
            pairs=(chosen or pairs)[:1]
        if key in ['wire','light']:
            groups=[]; rest=[]
            for thing in pairs:
                if key=='light' and thing[0].stem.startswith('S04_'):
                    if rest:groups.append(rest);rest=[]
                    groups.append([thing])
                else:
                    rest.append(thing)
                    if len(rest)==2:groups.append(rest);rest=[]
            if rest:groups.append(rest)
        else:groups=[[q] for q in pairs]
        i=0
        for objects in groups:
            heading=title if len(pairs)==1 else f'{title} · {i+1}'+(f'–{i+len(objects)}' if len(objects)>1 else '')
            i+=len(objects)
            if len(objects)==1 and objects[0][0].name=='User_Flow_Map_A4.svg':append(final,map_a4(objects[0][0]),toc,heading)
            else:append(final,exhibit(heading,objects,wide=True),toc,heading)
    path=(REPORTS/'TRPO10-Rakurs-Report-Private.pdf') if private else REPORTS/'TRPO10-Rakurs-Report.pdf'
    path.parent.mkdir(parents=True,exist_ok=True)
    save(final,path,toc,not private)
    if private:return
    for keys,path,title in [(['light','dark'],'TRPO10-Rakurs-Screens.pdf','Экраны в двух темах'),(['diagrams'],'TRPO10-Rakurs-Diagrams.pdf','Диаграммы')]:
        out=fitz.open();links=[]
        for key in keys:
            for src,cap in find_pairs(manifest,key):
                if src.name=='User_Flow_Map_A4.svg':
                    append(out,map_a4(src),links,cap)
                else:
                    chapter=(('Светлая · ' if key=='light' else 'Тёмная · ') if key in ['light','dark'] else '')+cap
                    append(out,exhibit(chapter,[(src,cap)],wide=True),links,chapter)
        if len(out):save(out,REPORTS/path,links)
        else:out.close()

if __name__=='__main__':
    import json
    parser=argparse.ArgumentParser()
    parser.add_argument('manifest',type=Path)
    parser.add_argument('--private',metavar='NAME_AND_GROUP',default='')
    a=parser.parse_args()
    build(json.loads(a.manifest.read_text()),a.private)

