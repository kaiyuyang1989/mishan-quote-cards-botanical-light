from pathlib import Path
from html import escape
from PIL import Image,ImageDraw,ImageFont
import json,re,hashlib,shutil,subprocess,math,sys
root=Path('collection');src=Path('.collection');spec=json.loads((src/'manifest.json').read_text())
allrows=json.loads(Path('发布总表.json').read_text())
catalog={c['id']:c for c in allrows}
records=sorted((json.loads(f.read_text()) for f in (root/'data').glob('*.json')),key=lambda c:c['i'])
expected={c['id']:c['revision'] for c in spec['cards']}
records=[c for c in records if c.get('revision')==expected[c['id']]]
print('Verified card records for this revision:',len(records),flush=True)
(src/'progress.json').write_text(json.dumps({'count':len(records)}))
if len(records)<len(spec['cards']):sys.exit(0)
assert len(records)==len(set(''.join(c['quote'].split()) for c in allrows))==348
covered=set()
for c in records:
    original=catalog[c['id']];assert c['id'] not in covered
    covered.add(c['id'])
    assert c['quote']==original['quote'] and c['source']==original['signature'] and c['caption']==original['caption']
    assert ''.join(c['rows'])==c['quote'].replace('\n','').replace('\r','')
    assert c['verifiedQR']==[1800,1080,720,480,390] and c['footer']=='-扎根本性成为爱-'
    for alt in c['aliases']:
        assert alt['id'] not in covered and ''.join(catalog[alt['id']]['quote'].split())==''.join(c['quote'].split()) and catalog[alt['id']]['signature']==alt['source'];covered.add(alt['id'])
    with Image.open(root/c['file']) as pic:assert pic.size==(1800,1800)
    with Image.open(root/c['thumb']) as pic:assert pic.size==(510,510)
assert covered==set(catalog)
# The two original images are the same design, with one corrected character in the second.
old=next(c for c in records if c['id']=='由心咨询_157')
new=next(c for c in records if c['id']=='由心咨询_158')
assert old['quote'].replace('倾听梦多传递的信息','倾听梦所传递的信息')==new['quote'] and old['source']==new['source']
new['aliases'].append(dict(id=old['id'],source=old['source'],variant=old['quote']))
records.remove(old)
for i,c in enumerate(records,1):c['i']=i
assert len(records)==347
assert len({c['photoDigest'] for c in records})==len({c['sourceURL'] for c in records})==347
assert len({c['sceneHash'] for c in records})==347
assert not any('zebra' in c['sourceURL'].lower() for c in records)
assert min(c['inkContrast'] for c in records)>=4.8
(root/'index.html').write_text((src/'gallery.html').read_text().replace('@@CARDS@@',json.dumps(records,ensure_ascii=False,separators=(',',':')).replace('</','<\\/')))
shutil.copy(src/'zip.js',root/'zip.js')
overview=root/'overviews';overview.mkdir(exist_ok=True)
rows=[];hue='#f8f6ef';font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',22)
for start in range(0,len(records),24):
    cards=records[start:start+24];w=4;unit=262
    im=Image.new('RGB',(4*unit+22,math.ceil(len(cards)/4)*(unit+22)+18),hue);d=ImageDraw.Draw(im)
    for j,c in enumerate(cards):
        x=12+(j%4)*unit;y=10+(j//4)*(unit+22)
        with Image.open(root/c['thumb']) as t:im.paste(t.resize((unit-8,unit-8),Image.Resampling.LANCZOS),(x,y))
        d.text((x+2,y+unit-6),str(c['i']).zfill(3),font=font,fill='#304c41')
    name='overviews/%02d.jpg'%(1+start//24);im.save(root/name,quality=90,optimize=True)
    if start%72==0:
        sm=im.copy();sm.thumbnail((690,1080));sm.save(src/('proof-%03d.jpg'%start),quality=84)
    rows.append('<figure><figcaption>第 %d–%d 张</figcaption><a href="%s"><img loading="lazy" src="%s" alt="第 %d 至 %d 张的卡片总览"></a></figure>'%(start+1,start+len(cards),name+'?v=light4',name+'?v=light4',start+1,start+len(cards)))
(root/'overview.html').write_text('<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>347 张金句总览 · 扎根本性</title><style>body{background:#faf8f1;color:#244435;font:17px/1.65 system-ui,sans-serif;max-width:1060px;margin:auto;padding:14px}a{color:inherit}h1{font:600 clamp(26px,4vw,40px) serif}figure{margin:25px 0}figcaption{margin-bottom:6px}img{width:100%;height:auto;display:block}</style><a href="./">返回米杉著作金句全集</a><h1>347 张金句总览</h1>'+''.join(rows)+'</html>')
def git(*args):return subprocess.check_output(['git',*args],text=True).strip()
git('add','--','collection');tree=git('write-tree')
import os,tempfile
# Keep intermediate records and the superseded card out of the public site tree.
with tempfile.TemporaryDirectory() as tmp:
    env=dict(os.environ,GIT_INDEX_FILE=str(Path(tmp)/'index'))
    def index(*args):return subprocess.check_output(['git',*args],env=env,text=True).strip()
    index('read-tree',tree+':collection');index('rm','--cached','-r','--','data',old['file'],old['thumb'])
    publictree=index('write-tree')
stats={'revision':spec['cards'][0]['revision'],'photos':len({c['photoDigest'] for c in records}),'minContrast':min(c['inkContrast'] for c in records),'count':len(records),'tree':publictree,'quotes':len(covered),'books':{b:sum(c['book']==b for c in records) for b in sorted({c['book'] for c in records})},'qrWidths':[min(c['qrWidth'] for c in records),max(c['qrWidth'] for c in records)],'qrMargins':[min(c['qrMargin'] for c in records),max(c['qrMargin'] for c in records)],'bytes':sum(f.stat().st_size for f in root.rglob('*') if f.is_file()),'body':[min(c['bodySize'] for c in records),max(c['bodySize'] for c in records)]}
(src/'release.json').write_text(json.dumps(stats,ensure_ascii=False));print(stats)
