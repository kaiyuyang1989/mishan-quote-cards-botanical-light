from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from PIL import Image,ImageOps,ImageDraw,ImageStat,ImageFilter
import urllib.request,json,io
root=Path('.relight')
photos=json.loads((root/'photos.json').read_text())
def item(args):
    n,p=args
    try:
        url='https://images.pexels.com/photos/{id}/pexels-photo-{id}.jpeg?auto=compress&cs=tinysrgb&w=3600&q=95'.format(**p)
        req=urllib.request.Request(url,headers={'User-Agent':'QuoteGallery/2.0'})
        with urllib.request.urlopen(req,timeout=24) as r, Image.open(io.BytesIO(r.read())) as im:
            if min(im.size)<1800:return None
            square=ImageOps.fit(ImageOps.exif_transpose(im).convert('RGB'),(180,180),method=Image.Resampling.LANCZOS)
        avg=ImageStat.Stat(square).mean
        dh=list(square.convert('L').resize((9,8)).getdata())
        h=sum((dh[y*9+x]>dh[y*9+x+1])<<(y*8+x) for y in range(8) for x in range(8))
        p.update(seq=n,avg=[round(x) for x in avg],dh=format(h,'016x'))
        return p,square
    except Exception as e:
        print(n,str(e)[:70],flush=True)
with ThreadPoolExecutor(12) as ex:done=[x for x in ex.map(item,enumerate(photos,1)) if x is not None]
print('preflight',len(done),len(photos))
assert len(done)>=225
(root/'reviewed.json').write_text(json.dumps([p for p,im in done],ensure_ascii=False))
for first in range(0,len(done),42):
    s=Image.new('RGB',(7*150,6*150),(245,244,235));d=ImageDraw.Draw(s)
    for i,(p,im) in enumerate(done[first:first+42]):
        x=i%7*150;y=i//7*150;s.paste(im.resize((146,130),Image.Resampling.LANCZOS),(x,y));d.text((x+3,y+132),str(p['seq'])+' '+p['theme'],fill='#182531')
    s.save(root/('contact-%02d.jpg'%(first//42)),quality=77,optimize=True)
