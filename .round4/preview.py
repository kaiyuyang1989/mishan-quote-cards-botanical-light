from PIL import Image,ImageOps,ImageDraw
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import io,json,urllib.request
p=Path('.round4')
cards=json.loads((p/'photos.json').read_text())
def source(c):
 n=c['id'];url=f'https://images.pexels.com/photos/{n}/pexels-photo-{n}.jpeg?auto=compress&cs=tinysrgb&w=3600&q=95'
 try:
  req=urllib.request.Request(url,headers={'User-Agent':'QuoteGallery/2.0'})
  with urllib.request.urlopen(req,timeout=45) as r: im=Image.open(io.BytesIO(r.read()))
  im.draft('RGB',(560,560));return ImageOps.fit(ImageOps.exif_transpose(im).convert('RGB'),(153,153))
 except Exception as e:print(n,str(e));return None
with ThreadPoolExecutor(8) as ex:images=list(ex.map(source,cards))
assert sum(bool(i) for i in images)>20
for j in range((len(cards)+27)//28):
 s=Image.new('RGB',(7*158,4*174),'#f8f7f0');d=ImageDraw.Draw(s)
 for k,im in enumerate(images[j*28:j*28+28]):
  x=k%7*158;y=k//7*174;c=cards[j*28+k]
  if im:s.paste(im,(x,y))
  d.text((x+2,y+155),c['key'],fill='#254033')
 s.save(p/f'contact{j}.jpg',quality=83)
