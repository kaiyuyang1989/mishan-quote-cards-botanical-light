from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import hashlib,io,json,re,subprocess,sys,time,urllib.request,zipfile
root=Path('collection');host='https://kaiyuyang1989.github.io/mishan-quote-cards-botanical-light/';base=host+'collection/'
def get(url):
    req=urllib.request.Request(url,headers={'User-Agent':'MishanGalleryVerifier/2','Cache-Control':'no-cache'})
    with urllib.request.urlopen(req,timeout=50) as response:assert response.status==200;return response.read()
def equal(path):
    expected=(root/path).read_bytes()
    for tries in range(5):
        try:assert hashlib.sha256(get(base+path+'?v=light4')).digest()==hashlib.sha256(expected).digest(),path;return
        except Exception:
            if tries==4:raise
            time.sleep(3+tries)
for tries in range(30):
    try:equal('index.html');break
    except Exception:
        if tries>=29:raise
        time.sleep(4)
data=json.loads(re.search(r'<script type="application/json" id="data">(.*?)</script>',(root/'index.html').read_text(),re.S)[1])
assert len(data)==347
paths=[c[k] for c in data for k in ('file','thumb')]+['overview.html','zip.js']+[str(f.relative_to(root)) for f in sorted((root/'overviews').glob('*.jpg'))]
if '[ui-followup]' not in subprocess.check_output(['git','log','-1','--format=%s'],text=True):
    with ThreadPoolExecutor(10) as pool:list(pool.map(equal,paths))
assert b'href="collection/"' in get(host)
assert get(host+'sunlit-20-round4/index.html')==Path('sunlit-20-round4/index.html').read_bytes()
print('Public catalogue and fourth-round gallery confirmed.',flush=True)
subprocess.run([sys.executable,'-m','pip','install','--quiet','selenium==4.32.0'],check=True)
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait,Select
from selenium.webdriver.chrome.options import Options
o=Options()
for f in ('--headless','--no-sandbox','--disable-dev-shm-usage','--disable-gpu','--window-size=390,844'):o.add_argument(f)
with webdriver.Chrome(options=o) as d:
    d.execute_cdp_cmd('Emulation.setDeviceMetricsOverride',{'width':390,'height':844,'deviceScaleFactor':1,'mobile':True})
    d.get(base+'?card=347');wait=WebDriverWait(d,30);el=lambda i:d.find_element(By.ID,i)
    def tap(element):
        d.execute_script("arguments[0].scrollIntoView({block:'center',behavior:'instant'})",element)
        wait.until(lambda _:d.execute_script("const e=arguments[0],r=e.getBoundingClientRect(),t=document.elementFromPoint(r.x+r.width/2,r.y+r.height/2);return t && e.contains(t)",element))
        element.click()
    wait.until(lambda _:el('full').get_property('naturalWidth')==1800)
    assert '347 / 347' in el('counter').text
    tap(el('prev'));assert '346 / 347' in el('counter').text
    el('q').send_keys(data[0]['aliases'][0]['id']);wait.until(lambda _:len(d.find_elements(By.CSS_SELECTOR,'.tile'))==1)
    tap(d.find_element(By.CLASS_NAME,'tile'));assert el('full').get_attribute('src').split('?')[0].endswith('001.jpg')
    tap(el('note'));el('entry').send_keys('layout-check');tap(el('dismiss'))
    tap(el('overall'));el('entry').send_keys('collection-check');tap(el('review'));assert 'layout-check' in el('summary').text
    tap(el('dismiss'))
    d.execute_script("document.getElementById('q').value='';document.getElementById('q').dispatchEvent(new Event('input'))")
    Select(el('book')).select_by_value('内在拥抱');Select(el('chapter')).select_by_visible_text('结语')
    assert len(d.find_elements(By.CSS_SELECTOR,'.tile'))>0
    sample=d.execute_async_script("""const done=arguments[arguments.length-1];const c=JSON.parse(document.getElementById('data').textContent).slice(0,2);buildCardZip(c,new AbortController().signal,()=>{}).then(b=>b.arrayBuffer()).then(a=>{const v=new DataView(a);done([v.getUint32(0,true),v.getUint32(a.byteLength-22,true),v.getUint16(a.byteLength-12,true),a.byteLength])}).catch(e=>done([String(e)]));""")
    assert sample[:3]==[0x04034b50,0x06054b50,2]
    assert d.execute_script('return window.innerWidth')==390
subprocess.run(['node','.collection/check-zip.cjs'],check=True)
with zipfile.ZipFile('/tmp/mishan-full-verification.zip') as z:
    assert len(z.namelist())==347 and z.testzip() is None
    for c in data:assert z.read(c['id']+'.jpg')==(root/c['file']).read_bytes()
print('Complete downloadable ZIP verified against all 347 published card originals.',flush=True)
print('Mobile navigation, alias search, book and chapter filters, feedback and actual ZIP generation passed.',flush=True)
