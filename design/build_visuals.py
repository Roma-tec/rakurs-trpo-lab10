from pathlib import Path
import xml.sax.saxutils as U, math, random, json, concurrent.futures, subprocess, sys
D=Path(__file__).parent
IDs=['Register','Home','NewProject','Editor','Media','Captions','Audio','Export','Settings']
NAMES=['Регистрация','Мои проекты','Новый проект','Монтаж','Медиатека','Субтитры','Звук','Экспорт','Настройки']
DARK=['#10101b','#171727','#202034','#39394c','#f7f5ff','#bdbbd8','#a996ff','#211546','#74e4c6','#4c3b75']
LIGHT=['#eeedf7','#ffffff','#f6f5fb','#d9d3e8','#232039','#57516d','#5f3dbe','#ffffff','#19765f','#e6dbff']
MONO=['#e8eaed','#ffffff','#f6f6f6','#b4b8bf','#222629','#52565c','#535b65','#ffffff','#4c5961','#c4cbd0']
class S:
 def __init__(s,p,name):
  s.bg,s.pan,s.soft,s.line,s.ink,s.mut,s.ac,s.on,s.good,s.tint=p;s.v=[];s.name=name;s.n=0
 def add(s,v):s.v.append(v)
 def r(s,x,y,w,h,c=None,rx=0,st=None):
  s.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{c or s.pan}"'+(f' stroke="{st}"' if st else '')+'/>')
 def t(s,x,y,txt,z=14,c=None,w=400,a='start',mono=False,tracking=0):
  s.add(f'<text x="{x}" y="{y}" fill="{c or s.ink}" font-family="DejaVu Sans'+(' Mono' if mono else '')+f'" font-size="{z}" font-weight="{w}" text-anchor="{a}" letter-spacing="{tracking}">{U.escape(str(txt))}</text>')
 def p(s,d,fill='none',st=None,sw=1,op=1):
  s.add(f'<path d="{d}" fill="{fill}" opacity="{op}"'+(f' stroke="{st}" stroke-width="{sw}" stroke-linecap="round" stroke-linejoin="round"' if st else '')+'/>')
 def l(s,x,y,a,b,c=None,w=1):s.p(f'M{x} {y}L{a} {b}',st=c or s.line,sw=w)
 def circ(s,x,y,r,c):s.add(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{c}"/>')
 def label(s,x,y,txt,c=None):s.t(x,y,txt,11,c or s.mut,700,mono=True,tracking=1)
 def card(s,x,y,w,h,fill=None):s.r(x,y,w,h,fill or s.pan,13,s.line)
 def btn(s,x,y,w,h,txt,primary=False):
  s.r(x,y,w,h,s.ac if primary else s.soft,9,None if primary else s.line)
  s.t(x+w/2,y+h/2+5,txt,13,s.on if primary else s.ink,700,'middle')
 def field(s,x,y,w,label,val):
  s.t(x,y,label,13,s.mut,600);s.r(x,y+12,w,46,s.soft,8,s.line);s.t(x+13,y+41,val,14,s.ink)
 def brand(s,x,y):
  s.r(x,y,42,38,s.ac,9);s.p(f'M{x+13} {y+10}L{x+30} {y+19}L{x+13} {y+28}Z',s.on);s.t(x+54,y+26,'РАКУРС',18,s.ink,800,tracking=2)
 def art(s,x,y,w,h,mode=0,gray=False):
  if getattr(s,'tier','')=='LoFi':
   s.r(x,y,w,h,s.soft,7,s.line);s.l(x,y,x+w,y+h,s.line);s.l(x+w,y,x,y+h,s.line)
   return
  gray=gray or bool(getattr(s,'tier',''))
  s.n+=1; tag=f'scene{s.n}'
  s.add(f'<defs><clipPath id="{tag}"><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="7"/></clipPath></defs><g clip-path="url(#{tag})">')
  palettes=[['#ffae79','#dd7784','#815685','#44395f','#161e3a','#ffffff','#ffd7a3'],['#80abbc','#c9aac1','#565a80','#33495c','#18273e','#ffffff','#ffe6ab'],['#bcb2e8','#e694a5','#985a78','#594359','#27213e','#ffffff','#ffc4aa']]
  A,B,C,F,G,Q,H=palettes[mode%3]
  if gray:A,B,C,F,G,Q,H=['#b8bdc7','#979fa9','#7b828e','#575e69','#34373f','#ffffff','#e5e9f1']
  s.add(f'<g transform="translate({x} {y}) scale({w/640} {h/360})">')
  s.r(0,0,640,360,B); s.r(0,0,640,162,A)
  s.circ(471,128,56,H)
  s.p('M0 166Q120 121 220 157T430 168T640 160V211H0Z',C,op=.72)
  for i in range(24):
   xx=8+i*26; hh=(i*17)%47+14
   s.r(xx,184-hh,19,hh,F)
   for j in range(2):
    if (i+j)%3==0:s.r(xx+3+j*7,174-hh,3,7,H)
  s.r(0,184,640,176,C)
  for i in range(22):
   yy=189+i*7;xx=(i*71)%618
   s.l(xx,yy,min(639,xx+40+i*3),yy,H if i%4==0 else B,1+(i%4)*.3)
  s.p('M0 286Q105 228 269 224Q424 224 640 265V360H0Z',G)
  s.p('M0 287Q127 232 275 227Q420 229 640 266',st=H,sw=3)
  for i in range(14):
   xx=22+i*44; yy=round(287-59*math.sin(math.pi*i/14)); s.l(xx,yy-39,xx,yy,G,4)
  s.p('M0 245Q123 193 274 192Q424 192 640 227',st=G,sw=4)
  s.p('M0 358L177 311L380 295L640 342',st=F,sw=2)
  s.p('M314 286L324 272L334 288L333 313L327 313L325 294L321 313L315 313Z','#c880a2')
  s.circ(324,267,5,Q)
  s.add('</g></g>')
 def foot(s):
  s.l(0,862,1440,862);s.label(27,884,'РАКУРС / ДИЗАЙН-ПРОТОТИП');s.label(1178,884,'ТРПО 10   •   ВАРИАНТ 02')
 def write(s,path):
  path.parent.mkdir(parents=True,exist_ok=True)
  path.write_text('<svg xmlns="http://www.w3.org/2000/svg" width="1440" height="900" viewBox="0 0 1440 900"><title>'+U.escape(s.name)+'</title>'+''.join(s.v)+'</svg>\n',encoding='utf8')
nav=[]; maps=[[] for i in range(9)]
def action(i,x,y,w,h,target,name,typ='NODE'):
 return dict(x=x,y=y,w=w,h=h,target=target,name=name,action=typ)
def cta(s,i,x,y,w,h,title,target,primary=True,typ='NODE'):
 s.btn(x,y,w,h,title,primary)
 a=action(i,x,y,w,h,target,title,typ)
 if a not in maps[i]:maps[i].append(a)
def shell(s,i,dark):
 s.r(0,0,1440,900,s.bg);s.r(0,0,1440,122,s.pan)
 s.brand(28,15);s.label(237,42,'СТУДИЯ ГОРОДСКИХ ИСТОРИЙ');s.btn(1331,16,80,40,'Свет' if dark else 'Тень')
 if i!=0:
  for j in range(1,9):
   x=28+(j-1)*143;y=74
   if i==j:s.r(x,y,133,35,s.tint,8)
   else:s.r(x,y,133,35,s.soft,8)
   s.t(x+66,97,NAMES[j],13,s.ac if i==j else s.mut,700,'middle')
   a=action(i,x,y,133,35,f'S{j+1:02}',NAMES[j])
   if a not in nav:nav.append(a)
 s.l(0,122,1440,122);s.foot()
def lead(s,i,h,sub):
 s.label(30,151,f'ПРОСТРАНСТВО / {i+1:02} · {NAMES[i].upper()}',s.ac)
 s.t(29,197,h,37,w=750);s.t(31,225,sub,14,s.mut)
def wave(s,x,y,w,amp,c,seed):
 if getattr(s,'tier','')=='LoFi':
  s.r(x,y-amp*.7,w,amp*1.4,s.line,5); return
 rng=random.Random(seed)
 for i in range(int(w/6)):
  h=(.12+rng.random()*.88)*amp*(.58+.42*abs(math.sin(i/8)))
  s.l(x+i*6,y-h,x+i*6,y+h,c,2)
def editor(s):
 i=3;lead(s,i,'Набережная после шести','Эпизод 01  /  черновой монтаж  /  00:48')
 cta(s,i,1235,164,175,48,'К экспорту','S08')
 s.card(29,253,278,339);s.t(49,286,'Исходники',19,w=700);s.label(49,309,'МЕДИА / 04')
 for j,(n,d) in enumerate([('01_Набережная','00:14'),('02_Репортёр','00:32'),('03_Мост','00:09')]):
  y=329+j*65;s.r(46,y,244,56,s.tint if j==0 else s.soft,8)
  s.art(54,y+7,68,42,j);s.t(131,y+23,n,12,w=650);s.t(131,y+42,d,11,s.mut,mono=True)
 cta(s,i,48,533,237,39,'Открыть медиатеку','S05',False)
 s.card(326,253,740,339);s.label(348,278,'ПРОГРАММНЫЙ МОНИТОР')
 s.art(347,291,698,247)
 s.r(369,309,94,23,'#19152b',4);s.t(382,325,'ДЕМО / 01',10,'#fff',700,mono=True)
 s.r(512,492,366,29,'#171421',5);s.t(695,512,'Здесь начинается вечерний маршрут.',14,'#fff',700,'middle')
 s.t(350,568,'00:00:12:14',13,s.good,700,mono=True); s.t(695,568,'◀   ▶   ▶|',15,s.mut,600,'middle');s.t(1041,568,'16:9 / 1080p',11,s.mut,600,'end',True)
 s.card(1085,253,325,339);s.t(1109,287,'Инспектор',19,w=700);s.label(1109,308,'ВЫБРАННЫЙ КЛИП')
 for j,(k,v) in enumerate([('Масштаб','100 %'),('Позиция X / Y','0 / 0'),('Непрозрачность','100 %'),('Громкость','−6 dB')]):
  y=324+j*46;s.l(1109,y+32,1385,y+32);s.t(1109,y+21,k,13,s.mut);s.t(1383,y+21,v,13,s.ink,700,'end',True)
 cta(s,i,1108,532,277,39,'Проверить субтитры','S06',False)
 s.card(29,610,1381,227);s.label(49,637,'ТАЙМЛАЙН / 25 FPS');s.t(1338,637,'100 %',12,s.mut,600,'end',True)
 for j in range(9):
  x=182+j*139;s.l(x,657,x,820,s.line);s.t(x+3,657,f'00:{j*6:02}',10,s.mut,mono=True)
 for j,(k,c) in enumerate([('V1  ВИДЕО',s.ac),('CC  ТИТРЫ','#cd8cd8'),('A1  ЗВУК',s.good)]):
  y=670+j*47;s.r(48,y,1340,37,s.soft,6);s.label(57,y+23,k)
  for jj,(a,w) in enumerate([(182,275),(467,373),(850,403)]):
   if j==1 and jj==2:continue
   s.r(a,y+3,w,31,s.tint if j==0 else s.pan,5,c)
   if j==2:wave(s,a+10,y+18,w-19,9,c,jj)
   else:s.t(a+10,y+22,(['Набережная','Репортёр','Мост'][jj] if j==0 else ['Вечерний маршрут','Город в одном кадре',''][jj]),11,s.ink,650)
 s.l(470,662,470,821,s.good,2);s.p('M463 662h14l-7 8Z',s.good)
def render(i,p,theme,tier=''):
 s=S(p,NAMES[i]+' · '+theme);s.tier=tier;shell(s,i,theme=='Dark')
 if i==3:editor(s)
 elif i==0:
  s.card(29,147,777,686);s.art(30,148,775,684)
  s.r(62,183,711,126,'#21152f',14);s.label(86,214,'№02 / ОБРАЗЦОВЫЙ МОНТАЖ','#cdbbff')
  s.t(86,258,'Город в одном кадре',40,'#ffffff',750)
  s.t(89,287,'Собери историю, которую захочется досмотреть.',15,'#eddbff')
  s.card(829,147,582,686);s.label(887,206,'НАЧАЛО РАБОТЫ',s.ac);s.t(887,262,'Вход в студию',36,w=750)
  s.t(887,300,'В прототипе данные не отправляются.',14,s.mut)
  s.field(887,364,458,'Имя профиля','Редактор демо')
  s.field(887,457,458,'Электронная почта','editor@example.test')
  cta(s,i,887,558,458,50,'Создать профиль (демо)','S02')
  cta(s,i,887,625,458,48,'Войти в демо','S02',False)
  s.t(887,729,'Можно войти без ввода данных.',13,s.mut)
 elif i==1:
  lead(s,i,'Мои проекты','Черновики, подборки и последние монтажи.')
  cta(s,i,1229,167,182,46,'Новый проект','S03')
  s.card(30,251,1380,338);s.art(31,252,798,336);s.label(865,296,'ПРОЕКТ НЕДЕЛИ / 01',s.ac)
  s.t(866,347,'Набережная после шести',29,w=750);s.t(867,383,'Черновик • 48 секунд • 1080p / 25 fps',14,s.mut)
  s.t(867,418,'Город, люди и последние минуты тёплого света.',13,s.mut)
  cta(s,i,866,481,233,47,'Открыть монтаж','S04')
  s.label(30,630,'ВИТРИНА / ДРУГИЕ ПРИМЕРЫ')
  for j,name in enumerate(['Пассажиры','Переход','Последний трамвай']):
   x=30+j*468;s.card(x,648,444,180);s.art(x+11,659,227,153,j)
   s.t(x+252,704,name,16,w=700);s.t(x+252,742,'Только пример',12,s.mut)
 elif i==2:
  lead(s,i,'Параметры нового проекта','Проверь формат кадров и частоту до начала монтажа.')
  s.card(30,253,675,579);s.card(725,253,686,579)
  s.field(60,313,602,'Название','Набережная после шести'); s.field(60,409,602,'Формат кадра','Горизонтальный 16:9')
  s.field(60,504,288,'Разрешение','1920 × 1080');s.field(370,504,292,'Частота кадров','25 fps')
  s.field(60,599,602,'Цвет и звук','Rec.709 • 48 кГц')
  s.label(753,301,'ПРЕДПРОСМОТР КАДРА');s.art(750,324,629,355)
  cta(s,i,1178,752,200,45,'Создать проект','S04')
  cta(s,i,751,752,164,45,'К проектам','S02',False)
 elif i==4:
  lead(s,i,'Медиатека проекта','Выбери исходники, проверь метаданные и вернись к монтажу.')
  s.card(30,252,990,580);s.card(1040,252,371,580)
  s.label(54,285,'ВИДЕО  04   /   ЗВУК  02   /   РИСУНКИ  00')
  for j,(n,d) in enumerate([('01_Набережная','00:14'),('02_Репортёр','00:32'),('03_Мост','00:09'),('04_Переход','00:07')]):
   x=55+(j%2)*475;y=308+(j//2)*247
   s.r(x,y,445,222,s.tint if j==0 else s.soft,10,s.line);s.art(x+8,y+8,430,168,j)
   s.t(x+12,y+199,n,13,w=700);s.t(x+430,y+199,d,12,s.mut,700,'end',True)
  s.t(1068,313,'01_Набережная',20,w=750);s.label(1068,340,'ВЫБРАННЫЙ КЛИП',s.ac)
  for j,(k,v) in enumerate([('Длительность','00:14'),('Разрешение','1920 × 1080'),('Частота','25 fps'),('Звук','Стерео 48 кГц')]):
   y=381+j*49;s.l(1068,y+23,1387,y+23);s.t(1068,y,k,13,s.mut);s.t(1387,y,v,13,w=600,a='end')
  s.t(1068,669,'В демо исходники предзагружены.',12,s.mut)
  cta(s,i,1067,740,320,48,'К монтажу','S04')
 elif i==5:
  lead(s,i,'Субтитры и титры','Текст реплики, порядок фраз и безопасная область кадра.')
  s.card(30,254,765,579);s.card(815,254,596,579);s.label(55,288,'ДОРОЖКА CC / 03 ФРАГМЕНТА')
  for j,(time,phrase) in enumerate([('00:02–00:07','Город просыпается у воды.'),('00:09–00:16','Здесь начинается вечерний маршрут.'),('00:21–00:26','Мост связывает два разных района.')]):
   y=316+j*87;s.r(53,y,719,71,s.tint if j==1 else s.soft,9,s.line)
   s.t(69,y+25,time,12,s.ac,700,mono=True);s.t(69,y+50,phrase,16,w=650)
  s.field(56,634,714,'Стиль','Белый текст • подложка 80% • по центру')
  s.label(843,287,'ПРОСМОТР / 16:9');s.art(839,309,548,328)
  s.r(882,552,463,41,'#20162e',7);s.t(1114,578,'Здесь начинается вечерний маршрут.',16,'#fff',700,'middle')
  s.t(842,688,'Проверка длины и переноса выполняется глазами.',12,s.mut)
  cta(s,i,1174,742,208,46,'К монтажу','S04')
 elif i==6:
  lead(s,i,'Звук проекта','Сведи голос, городской фон и музыку перед просмотром.')
  s.card(31,252,1053,581);s.card(1105,252,305,581)
  s.label(55,290,'МИКС / 48 КГЦ');s.t(1132,303,'Мастер',20,w=750)
  for j,(name,c,lvl) in enumerate([('A1 · Голос',s.ac,'−6 dB'),('A2 · Городской фон',s.good,'−14 dB'),('A3 · Музыка','#d48cc7','−20 dB')]):
   y=319+j*140;s.r(51,y,1012,117,s.soft,11,s.line)
   s.t(69,y+31,name,16,w=700);s.t(1038,y+30,lvl,13,c,700,'end',True)
   wave(s,70,y+77,967,30-j*5,c,31+j)
  for i0 in range(13):
   y=361+i0*25;c=s.good if i0>3 else s.ac
   s.r(1152,y,77,16,c if i0>1 else s.soft,3);s.r(1242,y,77,16,c if i0>2 else s.soft,3)
  s.t(1151,345,'L',13,s.mut,700);s.t(1242,345,'R',13,s.mut,700);s.t(1334,529,'−12',12,s.mut,mono=True)
  cta(s,i,1129,754,254,43,'К монтажу','S04')
 elif i==7:
  lead(s,i,'Экспорт проекта','Проверь последовательность, формат и диапазон перед выводом.')
  s.card(30,254,767,578);s.card(817,254,593,578)
  s.label(57,288,'ИТОГОВЫЙ КАДР / 00:48');s.art(57,312,715,382);s.t(57,736,'Набережная после шести',20,w=700)
  s.label(842,288,'НАСТРОЙКИ ВЫВОДА');s.field(841,333,544,'Имя','Naberezhnaya_after_six');s.field(841,415,544,'Тип файла','MP4 / H.264');s.field(841,497,544,'Размер и частота','1920 × 1080 • 25 fps');s.field(841,579,544,'Диапазон','Вся последовательность • 00:48')
  s.t(840,686,'Подтверждение является макетом. Файл не создаётся.',12,s.mut)
  cta(s,i,841,737,232,48,'К монтажу','S04',False);cta(s,i,1091,737,294,48,'Экспортировать','ExportSuccess',True,'OVERLAY')
 elif i==8:
  lead(s,i,'Настройки студии','Предпочтения внешнего вида и параметры нового проекта.')
  s.card(30,253,907,577);s.card(956,253,455,577)
  for j,(k,v) in enumerate([('Интерфейс','Русский'),('Частота проекта','25 fps'),('Сетка таймлайна','6 секунд'),('Безопасная область','10 % от краёв'),('Единицы громкости','dBFS')]):
   y=310+j*81;s.t(56,y,k,16,w=700);s.t(906,y,v,14,s.mut,a='end');s.l(56,y+22,908,y+22)
  s.label(980,291,'ВНЕШНИЙ ВИД');s.r(979,318,409,157,s.tint,9);s.t(1001,358,'Оформление рабочего места',17,w=750);s.t(1001,393,'Переключатель темы в шапке.',14,s.mut)
  s.t(980,532,'Параметры демонстрационные.',13,s.mut);cta(s,i,981,752,404,45,'К проектам','S02')
 if tier=='LoFi':
  # Blank image canvases and hide small display copy while keeping the information architecture.
  import re
  s.v=[q if not q.startswith('<text ') or not any(f'font-size="{n}"' in q for n in (10,11,12)) else '' for q in s.v]
 if tier:s.r(1088,14,219,43,s.soft,8,s.line);s.t(1197,41,tier+' / СХЕМА',12,s.mut,700,'middle')
 return s

def run(first=False):
 pairs=[]
 choices=[3] if first else list(range(9))
 for i in choices:
  id=f'S{i+1:02}_{IDs[i]}'
  for th,p in [('Dark',DARK),('Light',LIGHT)]:
   if first and th=='Light':continue
   f=D/f'export/screens/{id}_{th}.svg';render(i,p,th).write(f);pairs.append(f)
  if not first:
   for th in ['LoFi','HiFi']:render(i,MONO,th,th).write(D/f'export/prototypes/WF_{id}_{th}.svg')
 if not first:
  for th,p in [('Light',LIGHT),('Dark',DARK)]:
   s=S(p,'Ракурс: UI kit '+th);s.r(0,0,1440,900,s.bg)
   s.brand(35,28);s.label(36,111,'DESIGN SYSTEM / '+th.upper(),s.ac);s.t(34,171,'Набор компонентов',38,w=750)
   for j,(name,co) in enumerate(zip(['Фон','Поверхность','Текст','Акцент','Текст кнопки','Успех'],[s.bg,s.pan,s.ink,s.ac,s.on,s.good])):
    x=35+j*232;s.r(x,216,208,91,co,10,s.line);s.t(x,335,name,14,w=700);s.label(x,358,co)
   for j,(name,primary) in enumerate([('Действие',True),('Вторичное',False),('Недоступно',False)]):
    x=35+j*278
    if j<2:s.btn(x,430,244,47,name,primary)
    else:s.r(x,430,244,47,s.soft,9,s.line);s.t(x+122,459,name,13,s.mut,500,'middle')
   s.field(35,555,750,'Поле ввода','Демонстрационное значение');s.field(35,655,750,'Поле с ошибкой','Выберите допустимый формат');s.r(35,667,750,46,'none',8,'#be568c')
   s.card(846,425,554,360);s.t(870,465,'Таймлайн и статусы',20,w=750)
   for j,(name,c) in enumerate([('V1  Видео',s.ac),('CC  Титры','#cc83ca'),('A1  Аудио',s.good)]):
    y=510+j*72;s.r(869,y,478,54,s.soft,9,c);s.t(891,y+31,name,14,w=700)
    if j==2:wave(s,1021,y+26,302,13,c,13)
   s.foot();f=D/f'export/ui-kits/UI_Kit_{th}.svg';s.write(f);pairs.append(f)
  s=S(DARK,'Ракурс: moodboard');s.r(0,0,1440,900,s.bg);s.brand(35,28)
  s.label(36,112,'ХУДОЖЕСТВЕННОЕ НАПРАВЛЕНИЕ / 02',s.ac);s.t(34,173,'Монтажная после работы',38,w=750)
  for j in range(3):
   x=35+j*463;s.art(x,219,442,307,j)
   s.t(x,568,['Тёплый горизонт','Тени бетонных опор','Ритм городской линии'][j],18,w=750)
  for j,(k,v) in enumerate([('ФИОЛЕТ','управление'),('МЯТА','звук и готовность'),('РОЗОВЫЙ','субтитры и акценты')]):
   x=35+j*463;s.card(x,632,442,151);s.label(x+23,675,k,[s.ac,s.good,'#dc9cde'][j]);s.t(x+23,724,v,21,w=750)
  s.foot();f=D/'export/ui-kits/Moodboard.svg';s.write(f);pairs.append(f)
  model=dict(frame=dict(width=1440,height=900),themes=['Light','Dark'],commonNavigation=nav,themeSwitch=action(0,1331,16,80,40,'same-screen-other-theme','Сменить тему'),screens=[dict(id=f'S{i+1:02}',slug=n,title=NAMES[i],path=f'design/export/screens/S{i+1:02}_{n}_{{theme}}.svg',actions=maps[i]) for i,n in enumerate(IDs)])
  (D/'screen-map.json').write_text(json.dumps(model,ensure_ascii=False,indent=2),encoding='utf8')
 def export(f):
  out=f.with_suffix('.png'); subprocess.run(['inkscape',str(f),'--export-width=960','--export-filename='+str(out)],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
 with concurrent.futures.ThreadPoolExecutor(4) as e:list(e.map(export,pairs))
 print('rendered',len(pairs))
if __name__=='__main__':run('--first' in sys.argv)
