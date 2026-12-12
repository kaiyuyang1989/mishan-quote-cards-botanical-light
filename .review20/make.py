from pathlib import Path
from functools import lru_cache
from concurrent.futures import ThreadPoolExecutor
from PIL import Image,ImageOps,ImageDraw,ImageFont,ImageFilter,ImageEnhance,ImageStat,ImageChops,ImageColor
import io,json,math,re,urllib.request,time,zipfile,shutil,hashlib
import zxingcpp

items=json.loads(Path('.sunlit-src/edition.json').read_text());out=Path('sunlit-20');tmp=Path('/tmp/mishan-sunlit-fonts');tmp.mkdir(exist_ok=True)
for target in ('cards','thumbs'):(out/target).mkdir(parents=True,exist_ok=True)
def get(url):
 for n in range(4):
  try:
   with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'Mishan-Quote-Card-Review/1.0','Accept':'*/*'}),timeout=35) as r:return r.read()
  except Exception:
   if n==3:raise
   time.sleep(n+1)
def grab(task):
 path,url=task
 if not path.exists():path.write_bytes(get(url))
 return path
jobs=[(tmp/(s+'.otf'),'https://raw.githubusercontent.com/notofonts/noto-cjk/main/Serif/OTF/SimplifiedChinese/NotoSerifCJKsc-'+s+'.otf') for s in ('Medium','SemiBold')]
jobs+=[(tmp/(str(c['i'])+'.jpg'),c['imgurl']) for c in items]
with ThreadPoolExecutor(6) as pool:list(pool.map(grab,jobs))
@lru_cache(maxsize=150)
def ft(size,b=False):return ImageFont.truetype(str(tmp/(('SemiBold' if b else 'Medium')+'.otf')),round(size*1.5))
@lru_cache(maxsize=35)
def mf(size):return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf',round(size*1.5))
def px(v):return round(v*1.5)
@lru_cache(maxsize=14000)
def adv(ch,s,b):return ft(s,b).getlength(ch)/1.5+(0 if ch.isspace() else s*.018)
def rgb(s):return ImageColor.getrgb(s)
def make_plate(c):
 with Image.open(tmp/(str(c['i'])+'.jpg')) as f:
  im=ImageOps.fit(ImageOps.exif_transpose(f).convert('RGB'),(1800,1800),Image.Resampling.LANCZOS,centering=(.5,.48))
 if c['flip']:im=ImageOps.mirror(im)
 im=ImageEnhance.Color(im).enhance(1.095);im=ImageEnhance.Contrast(im).enhance(1.025)
 frames={1:(.89,.14,.01),3:(.84,.20,-.05),5:(.73,.32,-.10),6:(.80,.23,.33),7:(.76,.26,-.07),8:(.87,.12,.37),9:(.66,.41,-.06),15:(.78,.27,.21),18:(.67,.40,-.04),19:(.59,.43,-.02)}
 if c['i'] not in frames:return im
 s,xx,yy=frames[c['i']];w=round(1800*s);x=round(1800*xx);y=round(1800*yy);art=im.resize((w,w),Image.Resampling.LANCZOS);can=Image.new('RGB',im.size);can.paste(art,(x,y))
 if x>0:can.paste(art.crop((0,0,1,w)).resize((x,w)),(0,y))
 if x+w<1800:can.paste(art.crop((w-1,0,w,w)).resize((1800-x-w,w)),(x+w,y))
 if y>0:can.paste(can.crop((0,y,1800,y+1)).resize((1800,y)),(0,0))
 if y+w<1800:can.paste(can.crop((0,y+w-1,1800,y+w)).resize((1800,1800-y-w)),(0,y+w))
 m=Image.new('L',im.size,0);ImageDraw.Draw(m).rectangle((x+56,y+56,x+w-56,y+w-56),fill=255);m=m.filter(ImageFilter.GaussianBlur(78))
 sm=can.resize((90,90),Image.Resampling.LANCZOS).filter(ImageFilter.GaussianBlur(9)).resize(can.size,Image.Resampling.BICUBIC)
 return Image.composite(can,sm,m)
def settype(c):
 for size in range(c['size'],42,-1):
  z=round(size*1.13);step=round(size*(1.6 if size>=59 else 1.49));ms=round(size*1.36);mw=mf(ms).getlength('“')/1.5
  y=min(c['y'],827-((len(c['rows'])-1)*step+size))
  if y<34:continue
  runs=[];marks=[];boxes=[];high=[];seen=set();mids=[];fit=True
  for j,line in enumerate(c['rows']):
   flags=[False]*len(line)
   for t in c['accent']:
    at=line.find(t)
    if at>=0 and t not in seen:flags[at:at+len(t)]=[True]*len(t);seen.add(t)
   left=mw+5 if j==0 else 0;right=mw+5 if j==len(c['rows'])-1 else 0
   w=sum(adv(ch,z if b else size,b) for ch,b in zip(line,flags))
   total=w+left+right;start=600-total/2
   if start<38:fit=False;break
   x=start+left;base=y+.90*size+j*step
   if left:marks.append(('“',start,base-size*.44))
   if right:marks.append(('”',x+w+5,base+size*.14))
   mids.append(round((start+start+total)/2,6))
   for ch,b in zip(line,flags):
    s=z if b else size;a=adv(ch,s,b);runs.append((ch,x,base,s,b));(high if b else boxes).append((x,base-.72*s,x+a,base+.04*s));x+=a
  if fit and seen==set(c['accent']):return runs,marks,ms,boxes,high,size,mids
 raise RuntimeError('layout '+str(c['i']))
gamma=[((a/255+.055)/1.055)**2.4 if a>10 else a/3294.6 for a in range(256)]
def lum(p):return sum(f*gamma[v] for f,v in zip((.2126,.7152,.0722),p))
def ratio(a,b):
 x,y=sorted((a,b));return (y+.05)/(x+.05)
def samples(im,boxes,col):
 w=im.width;v=[];l=lum(col)
 for x,y,r,b in boxes:
  for dx,dy in [(0.24,.25),(.55,.6),(.8,.35)]:
   a=min(w-1,max(0,int((x+(r-x)*dx)*w/1200)));bb=min(w-1,max(0,int((y+(b-y)*dy)*w/1200)));v.append(ratio(lum(im.getpixel((a,bb))),l))
 v.sort();return v[int(len(v)*.1)] if v else 100
def expose(im,c,box,hi):
 tiny=im.resize((165,165),Image.Resampling.LANCZOS);ink,acc=map(rgb,(c['ink'],c['gold']))
 y0=min(z[1] for z in box+hi);y1=max(z[3] for z in box+hi);row=Image.new('L',(1,165));row.putdata([round(255*math.exp(-(max(0,y0-i*1200/165,i*1200/165-y1)/340)**2)) for i in range(165)]);mask=row.resize((165,165));inkmode=c['mode']=='ink'
 avg=ImageStat.Stat(tiny).mean;cream=(224,244,253) if avg[2]>avg[0] else (255,244,216)
 def apply(pic):
  lut=[round(255*(v/255)**(.54 if inkmode else 1.55)) for v in range(256)];f=pic.point(lut*3)
  if inkmode:return Image.blend(f,ImageChops.screen(f,Image.new('RGB',pic.size,cream)),.58)
  tone=(82,98,96) if c['i'] in (2,19) else (116,132,126)
  return ImageChops.multiply(f,Image.new('RGB',pic.size,tone))
 shifted=apply(tiny)
 for alpha in range(0,256,5):
  m=mask.point(lambda q:round(q*alpha/255));t=Image.composite(shifted,tiny,m);c1=samples(t,box,ink);c2=samples(t,hi,acc)
  if c1>=7.0 and c2>=5.0:break
 m=m.resize(im.size,Image.Resampling.BICUBIC)
 return (Image.composite(apply(im),im,m) if alpha else im),[round(c1,2),round(c2,2)]
def readableink(im,box,day,night):
 t=im.resize((165,165),Image.Resampling.BILINEAR);x,y,r,b=box
 cells=[(x+(r-x)*j/9,y,x+(r-x)*(j+1)/9,b) for j in range(9)]
 return max([day,night],key=lambda k:samples(t,cells,k))
def underlay(im,box,color):
 # Lift or shade only a difficult patch of foliage below fine source lettering.
 x,y,r,b=box;t=im.resize((165,165),Image.Resampling.BILINEAR)
 cells=[(a,y,r0,b) for a,r0 in [(x+(r-x)*j/8,x+(r-x)*(j+1)/8) for j in range(8)]]
 if samples(t,cells,color)>=5.8:return im
 bright=lum(color)<.35;paper=(255,248,231) if bright else (31,48,46)
 mask=Image.new('L',(300,300));ImageDraw.Draw(mask).rounded_rectangle((int(x/4)-10,int(y/4)-6,int(r/4)+10,int(b/4)+6),7,fill=255)
 mask=mask.filter(ImageFilter.GaussianBlur(10))
 for strength in (.12,.20,.28,.36):
  m=mask.point(lambda v:round(v*strength));test=Image.composite(Image.new('RGB',t.size,paper),t,m.resize(t.size))
  if samples(test,cells,color)>=5.8:break
 return Image.composite(Image.new('RGB',im.size,paper),im,m.resize(im.size,Image.Resampling.BICUBIC))
def italic(im,t,right,base,s,ink):
 f=ft(s);a,b,c,d=f.getbbox(t,anchor='ls');w=math.ceil(f.getlength(t));h=d-b+12
 m=Image.new('L',(w+58,h));ImageDraw.Draw(m).text((15,5-b),t,font=f,fill=255,anchor='ls');m=m.transform(m.size,Image.Transform.AFFINE,(1,.21,-h*.21,0,1,0),resample=Image.Resampling.BICUBIC);m=m.crop(m.getbbox());im.paste(ink,(px(right)-m.width,px(base)-m.height),m)
old=Image.open(Path('卡片')/'由心咨询_189.jpg');qr=old.crop((782,841,990,1049)).convert('RGB')
expected=zxingcpp.read_barcode(qr);assert expected is not None
def draw(c):
 assert ''.join(c['rows'])==c['quote'].replace('\n','').replace('\r','')
 im=make_plate(c);runs,marks,ms,body,hi,sz,mids=settype(c);assert all(n==600 for n in mids)
 im,contrast=expose(im,c,body,hi);ink,acc=map(rgb,(c['ink'],c['gold']));d=ImageDraw.Draw(im)
 for ch,x,y,s,b in runs:d.text((px(x),px(y)),ch,font=ft(s,b),fill=acc if b else ink,anchor='ls')
 for mark,x,y in marks:d.text((px(x),px(y)),mark,font=mf(ms),fill=acc,anchor='ls')
 m=re.match(r'(.*?)《(.*?)》\s*(第[一二三四五六七八九十]+章|前言|序言|译后记|结语)\s*(.*)',c['source']);assert m,c['source']
 auth,book,num,title=m.groups();book='《'+book+'》'
 if not title:title,num=num,''
 right=1120;base=884;aw=ft(32).getlength(auth)/1.5;bw=ft(38).getlength(book)/1.5;nw=ft(30).getlength(num)/1.5
 start=right-aw-12-bw-(14 if num else 0)-nw
 day=ink if c['mode']=='ink' else (44,63,62);night=ink if c['mode']=='ivory' else (255,251,239);si=readableink(im,(start,base-35,right,base+40),day,night)
 stleft=min(start-45,right-ft(31).getlength(title)/1.5-12)
 im=underlay(im,(stleft,base-42,right+4,base+47),si);d=ImageDraw.Draw(im)
 # The book and chapter remain right-aligned; foreground values follow the original photo.
 edge=(246,246,225) if lum(si)<.35 else (39,54,48)
 outline=tuple(round(.42*a+.58*b) for a,b in zip(si,edge))
 def text_at(coord,t,s,**kwargs):d.text(coord,t,font=ft(s),fill=si,stroke_width=1,stroke_fill=outline,**kwargs)
 d.line((px(start-45),px(base-10),px(start-13),px(base-10)),fill=si,width=2)
 text_at((px(start),px(base)),auth,32,anchor='ls');text_at((px(start+aw+12),px(base)),book,38,anchor='ls')
 if num:text_at((px(right),px(base)),num,30,anchor='rs')
 italic(im,title,right,base+43,31,si)
 footer='-扎根本性成为爱-';fi=readableink(im,(490,1129,710,1169),day,night)
 im=underlay(im,(469,1136,731,1170),fi);d=ImageDraw.Draw(im)
 d.text((px(600),px(1164)),footer,font=ft(29),anchor='ms',fill=fi)
 baseim=im.copy();filename=f"{c['i']:02}.jpg"
 for side,delta in [(n,o) for n in (100,104,108,112,116,120,124,128,132,136,140,144,150,156,168,180,190) for o in (0,2)]:
  im=baseim.copy();sw=px(side);im.paste(qr.resize((sw,sw),Image.Resampling.NEAREST),((1800-sw)//2,px(1124)-sw+delta));im.save(out/'cards'/filename,quality=94,subsampling=0,optimize=True)
  with Image.open(out/'cards'/filename) as f:checks=[bool((h:=zxingcpp.read_barcode(f.resize((w,w),Image.Resampling.LANCZOS))) and h.text==expected.text) for w in (1800,1080,720)]
  if all(checks):break
 else:raise ValueError('QR '+c['id'])
 im.resize((540,540),Image.Resampling.LANCZOS).save(out/'thumbs'/filename,quality=88,optimize=True)
 c.update(file='cards/'+filename,thumb='thumbs/'+filename,bodySize=sz,verifiedQR=[1800,1080,720],qrWidth=side,center=600,contrast=contrast)
 print(f"{c['i']:02} {c['id']} · {len(mids)} centered lines · {sz} · contrast {contrast} · QR {side}",flush=True)
for card in items:draw(card)
gallery=Path('.sunlit-src/index.html').read_text().replace('@@CARDS@@',json.dumps(items,ensure_ascii=False).replace('</','<\\/'));(out/'index.html').write_text(gallery)
sheet=Image.new('RGB',(1500,4*330),(249,248,241));d=ImageDraw.Draw(sheet)
for c in items:
 i=c['i']-1;x=(i%5)*300+3;y=(i//5)*330+3;im=Image.open(out/c['thumb']).resize((294,294),Image.Resampling.LANCZOS);sheet.paste(im,(x,y));d.text((x+2,y+299),f"{c['i']:02}   "+c['id'].replace('_',' '),font=ft(12),fill=(49,75,65))
sheet.save(out/'overview.jpg',quality=93,optimize=True)
with zipfile.ZipFile(out/'twenty-cards.zip','w',compression=zipfile.ZIP_STORED) as z:
 for c in items:z.write(out/c['file'],f"{c['i']:02}_"+c['id']+'.jpg')
 assert len(z.infolist())==20
print('Twenty proofs validated.')

import subprocess
def cmd(*args):
 return subprocess.check_output(['git',*args],text=True).strip()
cmd('add','--','sunlit-20')
tree=cmd('write-tree')
meta={'tree':cmd('rev-parse',tree+':sunlit-20')}
cmd('fetch','-q','--depth=1','origin','main')
meta.update(base_tree=cmd('rev-parse','FETCH_HEAD^{tree}'),base=cmd('rev-parse','FETCH_HEAD'))
Path('.sunlit-src/render-result.json').write_text(json.dumps(meta))
cmd('add','--','.sunlit-src/render-result.json')
