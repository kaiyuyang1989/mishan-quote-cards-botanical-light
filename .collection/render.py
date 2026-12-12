from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageOps,ImageFilter,ImageStat,ImageChops,ImageEnhance
import hashlib,io,json,math,os,re,shutil,subprocess,sys,time,urllib.request,zipfile
import urllib.parse
import zxingcpp

src=Path('.collection');out=Path('collection');cache=Path('/tmp/collection-assets');cache.mkdir(exist_ok=True)
slot=int(sys.argv[1]);workers=8
for d in ('cards','thumbs','data'): (out/d).mkdir(parents=True,exist_ok=True)
spec=json.loads((src/'manifest.json').read_text());pool=spec['photos'];cards=spec['cards']
catalog={x['id']:x for x in json.loads(Path('发布总表.json').read_text())}
edition=Path('sunlit-20-round4')
small=json.loads(re.search(r'<script id="data" type="application/json">(.*?)</script>',(edition/'index.html').read_text(),re.S)[1])
def fetch(url):
    for attempt in range(3):
        try:
            req=urllib.request.Request(url,headers={'User-Agent':'QuoteGallery/2.0'})
            with urllib.request.urlopen(req,timeout=32) as r:return r.read()
        except Exception:
            if attempt==2:raise
            time.sleep(1+attempt)

def photograph(c):
    dest=cache/(c['photo']+'.jpg')
    if not dest.is_file():
        raw=fetch(c['imgurl'])
        with Image.open(io.BytesIO(raw)) as im:assert min(im.size)>=1800,(c['photo'],im.size)
        dest.write_bytes(raw)
    return dest
# The release asset list is HTML from the publisher and carries the versioned download links.
asset_page=fetch('https://github.com/CyanoHao/Resource-Han-Rounded/releases/expanded_assets/v1.910').decode()
links=re.findall(r'href="([^"]+)"',asset_page)
font_link=next(href for href in links if 'CFF2-CN' in href.upper() and href.lower().endswith('.7z'))
font_url=urllib.parse.urljoin('https://github.com',font_link)
arc=cache/'rounded.7z';arc.write_bytes(fetch(font_url))
subprocess.run(['7z','x','-y',str(arc),'-o'+str(cache/'fonts')],stdout=subprocess.DEVNULL,check=True)
fontpath=next(p for p in (cache/'fonts').rglob('*') if p.suffix.lower()=='.otf')
@lru_cache(256)
def font(size,bold=False):
    f=ImageFont.truetype(str(fontpath),int(size))
    axes=f.get_variation_axes()
    values=[]
    for ax in axes:
        name=ax['name'].decode('utf8','replace').lower()
        val=(650 if bold else 485) if 'weight' in name else ax['maximum'] if 'round' in name else ax['default']
        values.append(min(ax['maximum'],max(ax['minimum'],val)))
    f.set_variation_by_axes(values)
    return f

@lru_cache(80)
def curl(size):
    return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf',size)

raw=Image.open(Path('.round4/wechat.png')).convert('RGB')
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
    assert seen==set(c['accent']),c['id']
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
            score=min(quantile(v,.10),8.0)+.27*min(quantile(v,.50),10)-abs(mid-ref)/285-.35*(quantile(lows+highs,.85)-quantile(lows+highs,.15))
            opts.append((score,firstbase,ink,acc,k))
    assert opts,(c['id'],n,step)
    return max(opts),small
def backdrop(im,mask,bright,detail=False,reinforce=False):
    """Feather the exposure around whole glyphs so strokes stay solid at phone size."""
    bbox=mask.getbbox()
    if bbox is None:return
    pad=28 if detail else 65
    x,y,r,b=bbox
    box=(max(0,x-pad),max(0,y-pad),min(im.width,r+pad),min(im.height,b+pad))
    cut=mask.crop(box)
    tiny=cut.resize(tuple(max(1,(s+2)//3) for s in cut.size),Image.Resampling.BOX)
    halo=tiny.filter(ImageFilter.MaxFilter(7 if detail else 11)).filter(ImageFilter.GaussianBlur(2.1 if detail else 4.6))
    halo=halo.resize(cut.size,Image.Resampling.BILINEAR)
    tint=(23,35,45) if bright else (255,250,230)
    area=im.crop(box)
    if not reinforce:
        local=area.resize(tiny.size,Image.Resampling.BOX).convert('L').filter(ImageFilter.GaussianBlur(4))
        def protection(v):
            need=(v-82)/102 if bright else (215-v)/110
            return round(255*(.24+.76*min(1,max(0,need))))
        halo=ImageChops.multiply(halo,local.point(protection).resize(cut.size,Image.Resampling.BILINEAR))
    area.paste(tint,(0,0),halo.point(lambda v:round(v*(.67 if detail else .76))))
    im.paste(area,box[:2])
def contrast_at_ink(im,mask,col):
    bbox=mask.getbbox()
    if bbox is None:return 21
    a=mask.crop(bbox)
    size=tuple(max(1,(s+3)//4) for s in a.size)
    levels=a.resize(size,Image.Resampling.BOX).getdata()
    pixels=im.crop(bbox).resize(size,Image.Resampling.BOX).getdata()
    target=luminance(col)
    vals=[contrast(target,luminance(pixel)) for coverage,pixel in zip(levels,pixels) if coverage>=125]
    return quantile(vals,.10) if vals else 21
def proof_ink(im,mask,col,bright,target):
    score=contrast_at_ink(im,mask,col)
    # Protect only this colour's strokes if the underlying petals or ripples still show through.
    if score<target:
        for _ in range(3):
            backdrop(im,mask,bright,True,True)
            score=contrast_at_ink(im,mask,col)
            if score>=target:break
    return score
def maskdraw(im,mask,col,bright,weight=1,detail=False):
    backdrop(im,mask,bright,detail)
    proof_ink(im,mask,col,bright,5.4 if detail else 5.8)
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
    im=scenery(c)
    c['photoDigest']=hashlib.sha256(photograph(c).read_bytes()).hexdigest()
    tiny=im.convert('L').resize((9,8),res)
    v=list(tiny.getdata())
    c['sceneHash']=format(sum((v[9*y+x]>v[9*y+x+1])<<(8*y+x) for y in range(8) for x in range(8)),'016x')
    for n in range(c.get('typeSize',86),42,-1):
        rows=lines(c,n)
        step=round(n*(1.77 if len(rows)<7 else 1.58 if len(rows)<10 else 1.47))
        available=min(round(c.get('last',.711)*1800),1343+c.get('sourceDrop',0)-118)-round(c.get('first',.083)*1800)-4
        if max(w for w,_ in rows)<1510 and (len(rows)-1)*step<available: break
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
    im=balance(im,bounds,(ink,acc),bright,5.4,.30,samples)
    masks=[Image.new('L',im.size) for _ in range(2)];pens=[ImageDraw.Draw(m) for m in masks]
    quotes=Image.new('L',im.size);qd=ImageDraw.Draw(quotes);qfont=curl(round(n*.94))
    for j,(w,runs) in enumerate(rows):
        x=900-w/2;baseline=base+step*j
        if j==0:qd.text((x-8,baseline-n*.35),'“',font=qfont,fill=255,anchor='rs')
        if j==len(rows)-1:qd.text((x+w+8,baseline+n*.03),'”',font=qfont,fill=255,anchor='ls')
        for txt,fs,b in runs:
            pens[int(b)].text((x,baseline),txt,font=font(fs,b),fill=255,anchor='ls');x+=width(txt,fs,b)
        assert abs(x-(900+w/2))<.01
    accent_mask=ImageChops.lighter(masks[1],quotes)
    backdrop(im,ImageChops.lighter(masks[0],accent_mask),bright)
    for m,color in ((masks[0],ink),(accent_mask,acc)):proof_ink(im,m,color,bright,6.0)
    c['inkContrast']=round(min(contrast_at_ink(im,masks[0],ink),contrast_at_ink(im,accent_mask,acc)),2)
    assert c['inkContrast']>=4.8,(c['id'],c['inkContrast'])
    im.paste(ink,(0,0),masks[0]);im.paste(acc,(0,0),accent_mask)
    right=1670;drop=c.get('sourceDrop',0)
    if c['id']=='内在拥抱_012':
        entries=[('米杉著　倪男奇译　《内在父母与内在小孩的拥抱》',48,1308),('第一部分　理解我们是谁　1我不是什么：人格',43,1367),('世界图书出版社',36,1415)]
    else:
        mat=re.fullmatch(r'(米杉《.*?》)\s*(第[一二三四五六七八九十百]+章|第一版译者序|前言|译后记|序言|结语)\s*(.*)',c['source'].strip())
        assert mat,c['id']
        book,chapter,title=mat.groups()
        entries=[(book+'  '+chapter,54,1343)]
        if title: entries.append((title,47,1411))
    total=max(width(t,sz,False) for t,sz,_ in entries)
    rect=(right-total,1284+drop,total,145)
    color,light=labelcolor(im.resize((96,96),res),rect)
    for txt,fs,linebase in entries:
        while width(txt,fs,False)>1470:fs-=1
        mark(im,txt,fs,right,linebase+drop,color,light,True)
    phrase='扎根本性成为爱';fs=41;tracking=6
    c['footer']='-'+phrase+'-'
    f=font(fs);span=sum(f.getlength(ch) for ch in phrase)+(len(phrase)-1)*tracking
    left=900-span/2;right_text=900+span/2;baseline=1744
    rect=(left-93,baseline-38,span+186,52)
    color,light=labelcolor(im.resize((96,96),res),rect)
    if 'footerInk' in c:color=tuple(c['footerInk']);light=True
    footer=Image.new('L',im.size);d=ImageDraw.Draw(footer);x=left
    for ch in phrase:
        d.text((x,baseline),ch,font=f,fill=255,anchor='ls');x+=f.getlength(ch)+tracking
    for sign,origin in ((-1,left),(1,right_text)):
        a=origin+sign*22;b=origin+sign*91
        d.polygon([(a,baseline-13.9),(a,baseline-10.9),(b,baseline-11.9)],fill=255)
    maskdraw(im,footer,color,light,detail=True)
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
    for inset,s in [(inset,s) for low,high in ((180,195),(195,207),(207,224),(224,246),(246,267)) for inset in (8,6,9,7) for s in ([184]+[w for w in range(low,high) if w!=184] if low==180 else list(range(low,high)))]:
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

def palette(c):
    return {'flower':['#382f40','#803f61','#fff7e9','#ffe4b2'],'tree':['#203e39','#345f37','#fff8ea','#fff0ad'],'mountain':['#1e3949','#1b5262','#fff8e5','#ffebaf'],'water':['#173d46','#78421f','#fff9ee','#ffe2a0'],'wildlife':['#343a34','#784321','#fff6e8','#ffdf91']}[c['theme']]
own=[c for c in cards if (c['i']-1)%workers==slot]
def render_one(c):
    original=catalog[c['id']]
    assert c['quote']==original['quote'] and c['source']==original['signature'] and ''.join(c['rows'])==c['quote'].replace('\n','').replace('\r','')
    info=out/'data'/('%03d.json'%c['i'])
    if info.is_file() and (out/c['file']).is_file() and (out/c['thumb']).is_file() and json.loads(info.read_text()).get('revision')==c.get('revision'):return
    c['revision']=c.get('revision')
    c.update(pool[c['photo']]);c.setdefault('colors',palette(c));draw(c)
    keys='revision i id book quote source caption aliases rows accent file thumb sourceURL photographer license mode verifiedQR qrWidth qrMargin bodySize footer inkContrast photoDigest sceneHash'.split()
    info.write_text(json.dumps({k:c[k] for k in keys},ensure_ascii=False));print('done',c['i'],flush=True)

failures=[]
for c in own:
    try:render_one(c)
    except Exception as error:
        import traceback
        traceback.print_exc()
        failures.append((c['i'],str(error)))
if failures:raise RuntimeError(failures)
