from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageOps,ImageFilter,ImageStat,ImageChops,ImageEnhance
import hashlib, io, json, math, os, re, shutil, subprocess, time, urllib.request, zipfile
import zxingcpp

src=Path('.round2')
out=Path('sunlit-20-round2')
cache=Path('/tmp/sunlit-round2'); cache.mkdir(exist_ok=True)
for folder in ('cards','thumbs'): (out/folder).mkdir(parents=True,exist_ok=True)
cards=json.loads((src/'edition.json').read_text())
catalog={x['id']:x for x in json.loads(Path('发布总表.json').read_text())}
first=json.loads(re.search(r'<script id="data" type="application/json">(.*?)</script>',Path('sunlit-20/index.html').read_text(),re.S)[1])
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
    with Image.open(p) as im: assert min(im.size)>=1800,(c['photo'],im.size)
    return p

previous={}
if (out/'index.html').is_file():
    records=json.loads(re.search(r'<script id="data" type="application/json">(.*?)</script>',(out/'index.html').read_text(),re.S)[1])
    previous={c['i']:c for c in records}
layout_version='landscape-rounded-v2'
def reusable(c):
    old=previous.get(c['i'],{})
    return old.get('layoutVersion',layout_version)==layout_version and all(old.get(k)==v for k,v in c.items()) and (out/c['file']).is_file() and (out/c['thumb']).is_file()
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

raw=Image.open(Path('卡片')/'由心咨询_189.jpg').crop((782,841,990,1049)).convert('RGB')
expected=zxingcpp.read_barcode(raw);assert expected is not None
res=Image.Resampling.LANCZOS
styles=[('#203f45','#804a1b','#fff7e9','#ffda92'),('#4d353d','#922c31','#fff5e6','#ffd392'),('#193e58','#006559','#fffaee','#a7f4e9'),('#24443c','#7b4320','#fff8e9','#ffdc97'),('#164056','#78451f','#fff9ed','#a0f4ec'),('#473c37','#713a28','#fff8ea','#ffdf97'),('#27394f','#863f63','#fffaee','#ffd6e3')]
def colorhex(col): return tuple(bytes.fromhex(col[1:]))
def luminance(c):
    return sum(w*((v/255/12.92) if v<=10 else ((v/255+.055)/1.055)**2.4) for w,v in zip((.2126,.7152,.0722),c))
def contrast(a,b): return (max(a,b)+.05)/(min(a,b)+.05)
def quantile(nums,q): return sorted(nums)[int(q*(len(nums)-1))]
sizecap=[119,126,127,107,115,113,112,115,125,91,108,142,111,125,144,109,106,111,132,110]
# Horizontal and vertical focal points select a genuine square crop for every composition.
focus=[(.50,.58),(.50,.50),(.50,.42),(.47,.50),(.53,.50),(.47,.50),(.52,.45),(.57,.50),(.52,.50),(.48,.50),(.53,.50),(.48,.49),(.49,.50),(.50,.50),(.51,.50),(.51,.50),(.51,.48),(.53,.50),(.48,.40),(.50,.52)]
anchors=[.32,.29,.30,.34,.31,.29,.37,.42,.30,.33,.34,.35,.31,.34,.29,.30,.27,.39,.30,.34]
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
            runs.append((line[l:r],round(n*1.105),True));a=r
        if a<len(line):runs.append((line[a:],n,False))
        compiled.append((sum(width(*run) for run in runs),runs))
    assert seen==set(c['accent'])
    return compiled
def scenery(c):
    with Image.open(photograph(c)) as f:
        return ImageOps.fit(ImageOps.exif_transpose(f).convert('RGB'),(1800,1800),method=res,centering=focus[c['i']-1])
def field_samples(small,rect):
    x,y,w,h=rect
    return [luminance(small.getpixel((min(95,max(0,int((x+w*dx)*96/1800))),min(95,max(0,int((y+h*dy)*96/1800)))))) for dx in (.05,.18,.34,.5,.66,.82,.95) for dy in (.22,.60,.83)]
def place(c,im,rows,n,step):
    small=im.resize((96,96),res); ref=anchors[c['i']-1]*1800
    cols=styles[(c['i']-1)%len(styles)];opts=[]
    first=975 if c['i']==17 else 225
    last=1370 if c['i']==17 else 1250
    for firstbase in range(first,last-(len(rows)-1)*step,26):
        mid=firstbase+(len(rows)-1)*step/2-n*.38
        lows=[];highs=[]
        for j,(w,runs) in enumerate(rows):
            x=900-w/2;baseline=firstbase+step*j
            for txt,sz,bold in runs:
                width1=width(txt,sz,bold)
                (highs if bold else lows).extend(field_samples(small,(x,baseline-sz*.82,width1,sz*.84)));x+=width1
        for k in (0,2):
            ink,acc=map(colorhex,cols[k:k+2])
            v=[contrast(luminance(ink),z) for z in lows]+[contrast(luminance(acc),z) for z in highs]
            score=min(quantile(v,.15),7.2)+.22*min(quantile(v,.50),9)-abs(mid-ref)/395
            opts.append((score,firstbase,ink,acc,k))
    assert opts,(c['id'],n,step)
    return max(opts),small
def maskdraw(im,mask,col,bright,weight=1,detail=False):
    box=mask.getbbox()
    if not box:return
    x,y,r,b=box; pad=32 if not detail else 16
    box=(max(0,x-pad),max(0,y-pad),min(1800,r+pad),min(1800,b+pad))
    m=mask.crop(box);opposite=(31,45,46) if bright else (255,249,229)
    blur=m.filter(ImageFilter.MaxFilter(7 if detail else 11)).filter(ImageFilter.GaussianBlur(5 if detail else 10))
    im.paste(opposite,box,blur.point(lambda p:round(p*(.82 if bright else .86)*weight)))
    edge=m.filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.GaussianBlur(1))
    im.paste(opposite,box,edge.point(lambda p:round(p*.65*weight)))
    im.paste(col,box,m)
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
    for n in range(sizecap[i],67,-1):
        rows=lines(c,n);step=round(n*1.63)
        if max(w for w,_ in rows)<1535 and (len(rows)-1)*step+n<1010: break
    else: raise ValueError(c['id'])
    (_,base,ink,acc,k),small=place(c,im,rows,n,step);bright=k==2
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
    entries=[(book+'  '+chapter,50,1408)]
    if title: entries.append((title,43,1472))
    for txt,fs,base in entries:
        while width(txt,fs,False)>1450:fs-=1
        w=width(txt,fs,False);color,light=labelcolor(small,(right-w,base-fs,w,fs));mark(im,txt,fs,right,base,color,light,True)
    footer='-扎根本性成为爱-';fs=39
    color,light=labelcolor(small,(725,1715,350,50))
    mark(im,footer,fs,900+width(footer,fs,False)/2,1749,color,light)
    for s in (154,160,166,172,178,184,190,200,208):
        final=im.copy();final.paste(raw.resize((s,s),Image.Resampling.NEAREST),((1800-s)//2,1689-s))
        final.save(out/c['file'],'JPEG',quality=94,subsampling=0,optimize=True)
        with Image.open(out/c['file']) as pic:
            if all((hit:=zxingcpp.read_barcode(pic.resize((w,w),res))) and hit.text==expected.text for w in (1800,1080,720)):break
    else: raise ValueError('QR '+c['id'])
    final.resize((510,510),res).save(out/c['thumb'],quality=89,optimize=True)
    c.update(mode='ivory' if bright else 'ink',qrWidth=s,verifiedQR=[1800,1080,720],center=900,bodySize=n,license='Pexels')
    print(c['i'],c['id'],n,base,s,flush=True)
for card in cards:
    if reusable(card):
        with Image.open(out/card['file']) as im:
            assert im.size==(1800,1800)
            assert all((hit:=zxingcpp.read_barcode(im.resize((w,w),res))) and hit.text==expected.text for w in (1800,1080,720))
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
