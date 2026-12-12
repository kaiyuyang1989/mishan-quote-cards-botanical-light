from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageOps,ImageFilter,ImageStat,ImageChops,ImageEnhance
import hashlib, io, json, math, os, re, shutil, subprocess, time, urllib.request, zipfile
import zxingcpp

src=Path('.round4')
out=Path('sunlit-20-round4')
cache=Path('/tmp/sunlit-round4'); cache.mkdir(exist_ok=True)
for folder in ('cards','thumbs'): (out/folder).mkdir(parents=True,exist_ok=True)
cards=json.loads((src/'edition.json').read_text())
catalog={x['id']:x for x in json.loads(Path('发布总表.json').read_text())}
first=json.loads(re.search(r'<script id="data" type="application/json">(.*?)</script>',Path('sunlit-20/index.html').read_text(),re.S)[1])
first+=json.loads(re.search(r'<script id="data" type="application/json">(.*?)</script>',Path('sunlit-20-round2/index.html').read_text(),re.S)[1])
first+=json.loads(re.search(r'<script id="data" type="application/json">(.*?)</script>',Path('sunlit-20-round3/index.html').read_text(),re.S)[1])
assert len({x['id'] for x in cards})==len({x['quote'] for x in cards})==20
assert not {x['quote'] for x in cards}&{x['quote'] for x in first}
for c in cards:
    assert c['quote']==catalog[c['id']]['quote'] and c['source']==catalog[c['id']]['signature']
    assert ''.join(c['rows'])==c['quote'].replace('\n','').replace('\r','')
    assert all(any(t in row for row in c['rows']) for t in c['accent'])

def fetch(url):
    for i in range(3):
        try:
            req=urllib.request.Request(url,headers={'User-Agent':'QuoteGallery/2.0'})
            with urllib.request.urlopen(req,timeout=65) as r: return r.read()
        except Exception:
            if i==2: raise
            time.sleep(2+i)

def photograph(c):
    p=cache/(c['photo']+'.jpg')
    if not p.is_file():
        p.write_bytes(fetch(c['imgurl']))
    with Image.open(p) as im: short=min(im.size)
    if short<1800:
        p.write_bytes(fetch(c['imgurl'].split('?')[0]))
    with Image.open(p) as im: assert min(im.size)>=1800,(c['photo'],im.size)
    return p

previous={}
if (out/'index.html').is_file():
    records=json.loads(re.search(r'<script id="data" type="application/json">(.*?)</script>',(out/'index.html').read_text(),re.S)[1])
    previous={c['i']:c for c in records}
layout_version='living-light-compact-3'
def reusable(c):
    old=previous.get(c['i'],{})
    return old.get('layoutVersion')==layout_version and all(old.get(k)==v for k,v in c.items()) and (out/c['file']).is_file() and (out/c['thumb']).is_file()
with ThreadPoolExecutor(7) as pool: list(pool.map(photograph,[c for c in cards if not reusable(c)]))
release=json.loads(fetch('https://api.github.com/repos/CyanoHao/Resource-Han-Rounded/releases/tags/v1.910'))
asset=next(a for a in release['assets'] if 'CFF2-CN' in a['name'].upper())
arc=cache/'rounded.7z';arc.write_bytes(fetch(asset['browser_download_url']))
subprocess.run(['7z','x','-y',str(arc),'-o'+str(cache/'fonts')],stdout=subprocess.DEVNULL,check=True)
fontpath=next(p for p in (cache/'fonts').rglob('*') if p.suffix.lower()=='.otf')
@lru_cache(256)
def font(size,bold=False):
    f=ImageFont.truetype(str(fontpath),int(size))
    axes=f.get_variation_axes()
    values=[]
    for ax in axes:
        name=ax['name'].decode('utf8','replace').lower()
        val=(620 if bold else 445) if 'weight' in name else ax['maximum'] if 'round' in name else ax['default']
        values.append(min(ax['maximum'],max(ax['minimum'],val)))
    f.set_variation_by_axes(values)
    return f

@lru_cache(80)
def curl(size):
    return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf',size)

raw=Image.open(src/'wechat.png').convert('RGB')
reference=Image.open(Path('卡片')/'由心咨询_189.jpg').crop((782,841,990,1049)).convert('RGB')
expected=zxingcpp.read_barcode(raw);assert expected is not None and expected.text==zxingcpp.read_barcode(reference).text
res=Image.Resampling.LANCZOS
styles=[('#203f45','#804a1b','#fff7e9','#ffda92'),('#4d353d','#922c31','#fff5e6','#ffd392'),('#193e58','#006559','#fffaee','#a7f4e9'),('#24443c','#7b4320','#fff8e9','#ffdc97'),('#164056','#78451f','#fff9ed','#a0f4ec'),('#473c37','#713a28','#fff8ea','#ffdf97'),('#27394f','#863f63','#fffaee','#ffd6e3')]
def colorhex(col): return tuple(bytes.fromhex(col[1:]))
def luminance(c):
    return sum(w*((v/255/12.92) if v<=10 else ((v/255+.055)/1.055)**2.4) for w,v in zip((.2126,.7152,.0722),c))
def contrast(a,b): return (max(a,b)+.05)/(min(a,b)+.05)
def quantile(nums,q): return sorted(nums)[int(q*(len(nums)-1))]
@lru_cache(12000)
def width(s,n,bold):return font(n,bold).getlength(s)
def lines(c,n):
    compiled=[];seen=set()
    for line in c['rows']:
        cuts=[]
        for word in c['accent']:
            if word not in seen and word in line:
                start=line.index(word);cuts.append((start,start+len(word)));seen.add(word)
        runs=[];a=0
        for l,r in sorted(cuts):
            if l>a:runs.append((line[a:l],n,False))
            runs.append((line[l:r],round(n*1.09),True));a=r
        if a<len(line):runs.append((line[a:],n,False))
        compiled.append((sum(width(*run) for run in runs),runs))
    assert seen==set(c['accent'])
    return compiled
def scenery(c):
    with Image.open(photograph(c)) as f:
        photo=ImageOps.fit(ImageOps.exif_transpose(f).convert('RGB'),(1800,1800),method=res,centering=tuple(c['crop']))
        photo=ImageEnhance.Color(photo).enhance(c.get('vibrance',1.075))
        lift=c.get('lightLift',0)
        if lift: photo=photo.point(lambda v:round(255*((v/255)**(1-lift))))
        return photo
def field_samples(small,rect):
    x,y,w,h=rect
    return [luminance(small.getpixel((min(95,max(0,int((x+w*dx)*96/1800))),min(95,max(0,int((y+h*dy)*96/1800)))))) for dx in (.05,.18,.34,.5,.66,.82,.95) for dy in (.22,.60,.83)]
def place(c,im,rows,n,step):
    small=im.resize((96,96),res); ref=c['anchor']*1800
    cols=c['colors'];opts=[]
    first=round(c.get('first',.115)*1800)
    last=min(round(c.get('last',.685)*1800),1343+c.get('sourceDrop',0)-118)
    for firstbase in range(first,last-(len(rows)-1)*step,26):
        mid=firstbase+(len(rows)-1)*step/2-n*.38
        lows=[];highs=[]
        for j,(w,runs) in enumerate(rows):
            x=900-w/2;baseline=firstbase+step*j
            for txt,sz,bold in runs:
                width1=width(txt,sz,bold)
                (highs if bold else lows).extend(field_samples(small,(x,baseline-sz*.82,width1,sz*.84)));x+=width1
        for k in ([c['inkMode']] if 'inkMode' in c else (0,2)):
            ink,acc=map(colorhex,cols[k:k+2])
            v=[contrast(luminance(ink),z) for z in lows]+[contrast(luminance(acc),z) for z in highs]
            score=min(quantile(v,.10),7.2)+.22*min(quantile(v,.50),9)-abs(mid-ref)/245
            opts.append((score,firstbase,ink,acc,k))
    assert opts,(c['id'],n,step)
    return max(opts),small
def maskdraw(im,mask,col,bright,weight=1,detail=False):
    im.paste(col,(0,0),mask)

def expose(im,rect,light_text,strength):
    # A continuous photographic exposure adjustment keeps detail and avoids outlining letterforms.
    if strength<=0: return im
    x,y,w,h=rect
    mid=y+h/2
    radius=(h*.52+320) if h>155 else 230
    # Graduated exposure follows the scene without a panel or a halo around the type.
    column=Image.new('L',(1,360))
    column.putdata([round(255*strength*math.exp(-((i*5-mid)/radius)**2)) for i in range(360)])
    mask=column.resize(im.size,Image.Resampling.BILINEAR)
    tone=(12,32,34) if light_text else (255,251,229)
    return Image.composite(Image.new('RGB',im.size,tone),im,mask)

def balance(im,rect,colors,light_text,target,limit,runs=None):
    regions=runs or [(rect,color) for color in colors]
    levels=[a for a in (0,.10,.18,.26,.34,.42,.49) if a<limit]+[limit]
    small_original=im.resize((96,96),res)
    tone=(12,32,34) if light_text else (255,251,229)
    mid=rect[1]+rect[3]/2
    radius=(rect[3]*.52+320) if rect[3]>155 else 230
    for amount in levels:
        vals=[]
        for (x,y,w,h),color in regions:
            ink_lum=luminance(color)
            for fx in (.04,.14,.27,.4,.52,.65,.78,.9,.97):
                for fy in (.18,.49,.80):
                    px=x+w*fx; py=y+h*fy
                    original=small_original.getpixel((min(95,max(0,int(px/18.75))),min(95,max(0,int(py/18.75)))))
                    mix=amount*math.exp(-((py-mid)/radius)**2)
                    lum=luminance(tuple(round((1-mix)*v+mix*t) for v,t in zip(original,tone)))
                    vals.append(contrast(lum,ink_lum))
        if quantile(vals,.085)>=target:break
    return expose(im,rect,light_text,amount)
def labelcolor(small,rect):
    samples=field_samples(small,rect)
    choices=[((255,250,235),True),((35,54,55),False)]
    return max(choices,key=lambda z:quantile([contrast(luminance(z[0]),p) for p in samples],.22))
def mark(im,txt,size,x,base,ink,bright,italic=False):
    f=font(size);pad=round(size*.8);bbox=f.getbbox(txt,anchor='ls');w=math.ceil(f.getlength(txt))+2*pad;h=bbox[3]-bbox[1]+2*pad
    layer=Image.new('L',(w,h)); d=ImageDraw.Draw(layer);d.text((pad,pad-bbox[1]),txt,font=f,fill=255,anchor='ls')
    if italic: layer=layer.transform(layer.size,Image.Transform.AFFINE,(1,.20,-.20*h/2,0,1,0),resample=Image.Resampling.BICUBIC)
    layer=layer.crop(layer.getbbox());m=Image.new('L',im.size);m.paste(layer,(int(x-layer.width),base-layer.height));maskdraw(im,m,ink,bright,.94,True)
def draw(c):
    im=scenery(c);i=c['i']-1
    for n in range(c.get('typeSize',86),53,-1):
        rows=lines(c,n);step=round(n*1.76)
        if max(w for w,_ in rows)<1440 and (len(rows)-1)*step+n<975: break
    else: raise ValueError(c['id'])
    (_,base,ink,acc,k),small=place(c,im,rows,n,step);bright=k==2
    wmax=max(w for w,_ in rows)
    bounds=(900-wmax/2,base-n,wmax,step*(len(rows)-1)+n*1.15)
    samples=[]
    for j,(w,runs) in enumerate(rows):
        x=900-w/2
        for txt,fs,bold in runs:
            length=width(txt,fs,bold)
            samples.append(((x,base+j*step-fs*.81,length,fs*.82),acc if bold else ink))
            x+=length
    im=balance(im,bounds,(ink,acc),bright,5.1,.46,samples)
    masks=[Image.new('L',im.size) for _ in range(2)];pens=[ImageDraw.Draw(m) for m in masks]
    quotes=Image.new('L',im.size);qd=ImageDraw.Draw(quotes);qfont=curl(round(n*.94))
    for j,(w,runs) in enumerate(rows):
        x=900-w/2;baseline=base+step*j
        if j==0:qd.text((x-8,baseline-n*.35),'“',font=qfont,fill=255,anchor='rs')
        if j==len(rows)-1:qd.text((x+w+8,baseline+n*.03),'”',font=qfont,fill=255,anchor='ls')
        for txt,fs,b in runs:
            pens[int(b)].text((x,baseline),txt,font=font(fs,b),fill=255,anchor='ls');x+=width(txt,fs,b)
        assert abs(x-(900+w/2))<.01
    for m,color in zip(masks+[quotes],[ink,acc,acc]):maskdraw(im,m,color,bright)
    mat=re.fullmatch(r'(米杉《.*?》)\s*(第[一二三四五六七八九十百]+章|前言|译后记|序言|结语)\s*(.*)',c['source']);assert mat
    book,chapter,title=mat.groups();right=1670
    drop=c.get("sourceDrop",0)
    entries=[(book+'  '+chapter,54,1343+drop)]
    if title: entries.append((title,47,1411+drop))
    total=max(width(t,sz,False) for t,sz,_ in entries)
    rect=(right-total,1284+drop,total,145)
    color,light=labelcolor(im.resize((96,96),res),rect)
    im=balance(im,rect,(color,),light,4.8,.36)
    for txt,fs,linebase in entries:
        while width(txt,fs,False)>1470:fs-=1
        mark(im,txt,fs,right,linebase,color,light,True)
    phrase='扎根本性成为爱';fs=41;tracking=6
    c['footer']='-'+phrase+'-'
    f=font(fs);span=sum(f.getlength(ch) for ch in phrase)+(len(phrase)-1)*tracking
    left=900-span/2;right_text=900+span/2;baseline=1744
    rect=(left-93,baseline-38,span+186,52)
    color,light=labelcolor(im.resize((96,96),res),rect)
    if 'footerInk' in c:color=tuple(c['footerInk']);light=True
    im=balance(im,rect,(color,),light,5.3,c.get('footerLimit',.29))
    d=ImageDraw.Draw(im);x=left
    for ch in phrase:
        d.text((x,baseline),ch,font=f,fill=color,anchor='ls');x+=f.getlength(ch)+tracking
    for sign,origin in ((-1,left),(1,right_text)):
        a=origin+sign*22;b=origin+sign*91
        d.polygon([(a,baseline-13.9),(a,baseline-10.9),(b,baseline-11.9)],fill=color)
    scales=[1800,1080,720,480,390]
    # Sample a surrounding photo tile aligned to every final verification grid.
    tile=im.crop((720,1320,1080,1740))
    source=raw.crop((8,8,134,134))
    assert zxingcpp.read_barcode(source).text==expected.text
    fit=None
    def detects(pic):
        hit=zxingcpp.read_barcode(pic)
        return hit and hit.text==expected.text
    # A small source margin and a whole-image decoding check keep the badge unobtrusive.
    for inset,s in [(inset,s) for low,high in ((180,195),(195,207),(207,224),(224,246)) for inset in (8,6,9,7) for s in range(low,high)]:
        source=raw.crop((inset,inset,142-inset,142-inset))
        logo=source.resize((s,s),Image.Resampling.NEAREST)
        for dx,dy in ((0,0),(-1,0),(1,0),(0,-1),(0,1),(-1,1),(1,1),(-2,-1),(2,2),(1,-2),(-2,2),(2,-2),(0,3),(-3,0),(2,1),(-1,2),(3,2),(-3,-2),(0,-8),(2,-9),(-2,-11),(1,7),(-2,6),(0,-16),(0,11),(1,-16),(2,9)):
            xy=((360-s)//2+dx,364-s+dy)
            sample=tile.copy();sample.paste(logo,xy)
            if not detects(sample.resize((78,91),res)) or not detects(sample.resize((96,112),res)):continue
            final=im.copy();final.paste(logo,(xy[0]+720,xy[1]+1320))
            final.save(out/c['file'],'JPEG',quality=94,subsampling=0,optimize=True)
            with Image.open(out/c['file']) as pic:
                passed=[w for w in scales if detects(pic.resize((w,w),res))]
            if len(passed)==len(scales):fit=(s,dx,dy);break
        if fit:break
    if fit is None: raise ValueError('compact QR '+c['id'])
    c['qrMargin']=round(s*(13-inset)/(142-2*inset))
    final.resize((510,510),res).save(out/c['thumb'],quality=89,optimize=True)
    c.update(baseline=base,mode='ivory' if bright else 'ink',qrWidth=s,verifiedQR=passed,center=900,bodySize=n,license='Unsplash' if 'unsplash.com' in c['sourceURL'] else 'Pexels')
    print(c['i'],c['id'],n,base,s,flush=True)
for card in cards:
    if reusable(card):
        with Image.open(out/card['file']) as im:
            assert im.size==(1800,1800)
            assert all((hit:=zxingcpp.read_barcode(im.resize((w,w),res))) and hit.text==expected.text for w in (1800,1080,720,480,390))
        card.update(previous[card['i']])
    else: draw(card)
    card['layoutVersion']=layout_version
(out/'index.html').write_text((src/'gallery.html').read_text().replace('@@CARDS@@',json.dumps(cards,ensure_ascii=False).replace('</','<\\/')))
sheet=Image.new('RGB',(1680,5*452+52),(249,247,239));d=ImageDraw.Draw(sheet)
for c in cards:
    j=c['i']-1;x=29+j%4*409;y=28+j//4*452
    with Image.open(out/c['thumb']) as img:sheet.paste(img.resize((394,394),res),(x,y))
    d.text((x,y+410),f"{c['i']:02}  ·  "+c['accent'][0],font=font(22),fill=(44,69,61))
sheet.save(out/'overview.jpg',quality=93,optimize=True);sheet.thumbnail((840,1156));sheet.save(src/'proof.jpg',quality=79)
with zipfile.ZipFile(out/'twenty-cards.zip','w',compression=zipfile.ZIP_STORED) as z:
    for c in cards:z.write(out/c['file'],f"{c['i']:02}_{c['id']}.jpg")
with zipfile.ZipFile(out/'twenty-cards.zip') as z:
    assert len(z.namelist())==20 and z.testzip() is None
    for c,name in zip(cards,z.namelist()): assert z.read(name)==(out/c['file']).read_bytes()
