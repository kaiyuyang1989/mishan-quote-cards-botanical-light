import hashlib, json, urllib.request, time, shutil, subprocess, re
from pathlib import Path
base='https://kaiyuyang1989.github.io/mishan-quote-cards-botanical-light/sunlit-20/'
root=Path('sunlit-20')
def fetch(p):
 req=urllib.request.Request(base+p,headers={'User-Agent':'QuoteGalleryReview/1.0','Cache-Control':'no-cache'})
 with urllib.request.urlopen(req,timeout=22) as response:
  assert response.status==200
  return response.read()
def digest(b):return hashlib.sha256(b).digest()
for attempt in range(22):
 try:
  live=fetch('index.html')
  assert digest(live)==digest((root/'index.html').read_bytes())
  break
 except Exception as e:
  print('Waiting for Pages',attempt+1,e,flush=True)
  if attempt==21:raise
  time.sleep(8)
cards=json.loads(re.search(r'<script id="data" type="application/json">(.*?)</script>', live.decode(),re.S).group(1))
assert len(cards)==20 and all(c['center']==600 for c in cards)
for name in ('cards/01.jpg','cards/20.jpg','overview.jpg','twenty-cards.zip'):
 remote=fetch(name)
 assert digest(remote)==digest((root/name).read_bytes()),name
 print('Verified published',name,len(remote),flush=True)
browser=shutil.which('google-chrome') or shutil.which('chromium') or shutil.which('chromium-browser')
assert browser
from html.parser import HTMLParser
class Inspect(HTMLParser):
 def __init__(self):super().__init__();self.tiles=0;self.card=None
 def handle_starttag(self,tag,attrs):
  d=dict(attrs)
  if tag=='button' and d.get('class')=='tile':self.tiles+=1
  if tag=='img' and d.get('id')=='full':self.card=d.get('src')
result=subprocess.run([browser,'--headless','--disable-gpu','--no-sandbox','--disable-dev-shm-usage','--dump-dom','--virtual-time-budget=6000',base+'?card=20'],capture_output=True,text=True,check=True,timeout=45)
p=Inspect();p.feed(result.stdout)
assert p.tiles==20 and p.card=='cards/20.jpg',(p.tiles,p.card)
print('Browser verified collection of 20 tiles and selected card 20.')
