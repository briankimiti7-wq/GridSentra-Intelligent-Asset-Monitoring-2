import os,sys,json,tempfile
from pathlib import Path
os.environ['GRIDSENTRA_DATA_DIR']=tempfile.mkdtemp()
sys.path.insert(0,os.getcwd())
from professional_api import app
from fastapi.testclient import TestClient
from playwright.sync_api import sync_playwright
client=TestClient(app,base_url='http://127.0.0.1:8530',client=('127.0.0.1',12345))
root=Path('webui'); html=(root/'index.html').read_text();html=html.replace('<link rel="stylesheet" href="style.css">','<style>'+(root/'style.css').read_text()+'</style>')
for f in ['vendor/react.js','vendor/react-dom.js','app.js']:html=html.replace(f'<script src="{f}"></script>','<script>'+(root/f).read_text().replace('</script','<\\/script')+'</script>')
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);page=b.new_page(viewport={'width':1920,'height':1080}); errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
 def request(source,url,opts):
  opts=opts or {};r=client.request(opts.get('method','GET'),url,content=opts.get('body'),headers={'origin':'http://127.0.0.1:8530','content-type':'application/json'});return {'ok':r.is_success,'body':r.text}
 page.expose_binding('backend',request)
 page.set_content(html.replace('<div id="root"></div>','<div id="root"></div><script>window.fetch=async(u,o)=>{let r=await window.backend(u,o);return {ok:r.ok,text:async()=>r.body,json:async()=>JSON.parse(r.body)}};</script>'))
 page.get_by_text('Registered assets',exact=True).wait_for(timeout=120000);page.locator('.equipment-photo').wait_for();page.screenshot(path='verification/unified/dashboard.png',full_page=True);print('Dashboard rendered')
 page.get_by_text('Selected equipment',exact=True).wait_for(); assert page.locator('.quick').count()==0; page.get_by_role('button',name='Open equipment page',exact=True).first.click(); page.get_by_text('Equipment details',exact=True).wait_for(); page.screenshot(path='verification/unified/equipment.png',full_page=True); print('Equipment details opened')
 page.get_by_role('button',name='Substation Digital Twin').first.click();page.get_by_role('button',name='Generator 11 kV',exact=True).wait_for();page.screenshot(path='verification/unified/generation.png',full_page=True);page.get_by_role('button',name='Generator 11 kV',exact=True).click();page.get_by_text('Monitored features',exact=True).wait_for();print('Generator navigation passed')
 page.get_by_role('button',name='Substation Digital Twin').first.click();page.get_by_role('button',name='Topology editor').click();page.get_by_role('button',name='Save layout').click();page.get_by_role('button',name='Save layout').wait_for(state='hidden');print('Topology save passed')
 page.locator('header select').first.select_option('INDUSTRIAL');page.get_by_role('button',name='Solar PV array',exact=True).wait_for(timeout=120000);page.screenshot(path='verification/unified/industrial.png',full_page=True);print('Industrial rendered');assert not errors,errors;b.close()
