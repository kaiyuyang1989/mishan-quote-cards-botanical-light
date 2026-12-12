from PIL import Image,ImageOps,ImageDraw
from pathlib import Path
import json,io,urllib.request,concurrent.futures
p=Path('.round3')
cs=json.loads((p/'photos.json').read_text())
def grab(c):
 try:
  n=c['id'];u='https://images.pexels.com/photos/'+n+'/pexels-photo-'+n+'.jpeg?auto=compress&w=540'
  with urllib.request.urlopen(u,timeout=25) as r:im=Image.open(io.BytesIO(r.read())).convert('RGB')
  return ImageOps.fit(im,(156,156))
 except Exception as e:print(n,str(e));return None
with concurrent.futures.ThreadPoolExecutor(8) as ex:imgs=list(ex.map(grab,cs))
for j in range(2):
 sheet=Image.new('RGB',(6*160,4*178),'#faf9f3');d=ImageDraw.Draw(sheet)
 for k,im in enumerate(imgs[j*24:j*24+24]):
  x=k%6*160;y=k//6*178;c=cs[j*24+k]
  if im:sheet.paste(im,(x,y))
  d.text((x+2,y+159),str(c['i'])+'-'+str(c['opt']),fill='#123c3a')
 sheet.save(p/f'contact{j}.jpg',quality=86)
