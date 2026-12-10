import os,sys,tempfile,subprocess,time
from pathlib import Path
sys.path.insert(0,os.getcwd());os.environ['GRIDSENTRA_DATA_DIR']=tempfile.mkdtemp();os.environ['GRIDSENTRA_WEB_PORT']='18765'
from gridsentra.config import Config
from gridsentra.db import Store
from gridsentra.service import seed,demo_tick
for org in ['KENGEN','INDUSTRIAL']:
 s=Store(Config.load(),org);seed(s);demo_tick(s)
from playwright.sync_api import sync_playwright
p=subprocess.Popen([sys.executable,'-m','uvicorn','professional_api:app','--port','18765'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
try:
 time.sleep(2)
 with sync_playwright() as w:
  b=w.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']); page=b.new_page(viewport={'width':1600,'height':1000}); errors=[];page.on('pageerror',lambda e:errors.append(str(e)));page.goto('http://127.0.0.1:18765');page.locator('.equipment-photo').wait_for(timeout=60000);page.get_by_text('Operating measurements',exact=True).wait_for();page.screenshot(path='verification/r2/operations.png',full_page=True)
  page.locator('header select').first.select_option('INDUSTRIAL');page.locator('.equipment-photo').wait_for(timeout=60000);page.get_by_label('Equipment category').select_option('solar');page.locator('img[src$="solar.png"]').wait_for();page.wait_for_function("document.querySelector('img.equipment-photo').naturalWidth===1200");page.screenshot(path='verification/r2/solar.png',full_page=True);page.get_by_role('button',name='Open equipment page',exact=True).first.click();page.get_by_text('Equipment details',exact=True).wait_for();page.locator('img[src$="solar.png"]').wait_for();page.screenshot(path='verification/r2/equipment.png',full_page=True);assert not errors,errors;print('Direct HTTP Chromium: operations, industrial selector, solar image, equipment navigation passed; no JS errors');b.close()
finally:p.terminate();p.wait()
