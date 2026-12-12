from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser
from pathlib import Path
import hashlib, json, re, shutil, subprocess, time, urllib.request
base='https://kaiyuyang1989.github.io/mishan-quote-cards-botanical-light/sunlit-20-round4/'
root=Path('sunlit-20-round4')
def get(path):
    req=urllib.request.Request(base+path,headers={'User-Agent':'MishanPublicationCheck/2.0','Cache-Control':'no-cache'})
    with urllib.request.urlopen(req,timeout=45) as response:
        assert response.status==200
        return response.read()
def verified(path):
    expected=(root/path).read_bytes()
    for attempt in range(5):
        try:
            body=get(path)
            assert hashlib.sha256(body).digest()==hashlib.sha256(expected).digest(),path
            return len(body)
        except Exception:
            if attempt==4:raise
            time.sleep(4)
for attempt in range(24):
    try:
        assert get('index.html')==(root/'index.html').read_bytes()
        break
    except Exception:
        if attempt==23:raise
        time.sleep(6)
s=(root/'index.html').read_text()
data=json.loads(re.search(r'<script id="data" type="application/json">(.*?)</script>',s,re.S)[1])
paths=['overview.jpg','twenty-cards.zip']+[c[key] for c in data for key in ('file','thumb')]
with ThreadPoolExecutor(6) as ex: sizes=list(ex.map(verified,paths))
print(f'Live page and {len(paths)} files matched the checked originals, {sum(sizes)} bytes.',flush=True)
import sys
subprocess.run([sys.executable,'-m','pip','install','--quiet','selenium==4.32.0'],check=True)
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
o=webdriver.ChromeOptions()
for a in ('--headless','--no-sandbox','--disable-dev-shm-usage','--disable-gpu','--window-size=412,915'): o.add_argument(a)
with webdriver.Chrome(options=o) as browser:
    browser.get(base+'?card=20')
    wait=WebDriverWait(browser,30);find=lambda id:browser.find_element(By.ID,id)
    wait.until(lambda _:len(browser.find_elements(By.CSS_SELECTOR,'.tile'))==20 and find('full').get_property('naturalWidth')==1800)
    assert find('counter').text.startswith('20') and find('full').get_attribute('src').split('?')[0].endswith('20.jpg')
    find('giveNote').click();find('entry').send_keys('layout-check');find('dismiss').click()
    find('prev').click();find('giveNote').click();assert not find('entry').get_attribute('value');find('dismiss').click()
    find('giveOverall').click();find('entry').send_keys('collection-check');find('dismiss').click()
    browser.refresh();wait.until(lambda _:len(browser.find_elements(By.CSS_SELECTOR,'.tile'))==20)
    find('topOverall').click();assert find('entry').get_attribute('value')=='collection-check';find('dismiss').click()
    find('next').click();find('giveNote').click();assert find('entry').get_attribute('value')=='layout-check'
    find('reviewAll').click();assert 'collection-check' in find('summaryNotes').text and 'layout-check' in find('summaryNotes').text
print('Mobile viewport verified: image, gallery, navigation, individual feedback and collection feedback.',flush=True)
