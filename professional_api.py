from fastapi import FastAPI, HTTPException, Request
from fastapi.staticfiles import StaticFiles
from gridsentra.config import Config, ROOT
from gridsentra.registry import organisations
from gridsentra.branding import SHORT_NAMES, site_label, report_logo
from gridsentra.db import Store, sites, get_state, put_state, samples
from gridsentra.service import snapshot, seed, log
from gridsentra.twin import layout, asset_id
from gridsentra.live_twin import validate_layout, metrics
from gridsentra.operating import readings
from gridsentra.presentation import EQUIPMENT
import json, os
app=FastAPI(docs_url=None,redoc_url=None)
cfg=Config.load()
# Local laptop preview only; never bypass site authentication.
def guard(request):
    if cfg.mode!='laptop' or request.client.host not in ('127.0.0.1','::1'): raise HTTPException(403,'Local laptop workspace only; use existing authenticated application for site mode')
    if request.method!='GET' and request.headers.get('origin') not in tuple(f'http://{host}:{os.getenv("GRIDSENTRA_WEB_PORT","8530")}' for host in ('127.0.0.1','localhost')): raise HTTPException(403,'Invalid origin')
    if request.headers.get('host','').split(':')[0] not in ('127.0.0.1','localhost'): raise HTTPException(403,'Invalid host')
def store_for(org):
    if org not in organisations(cfg): raise HTTPException(404)
    s=Store(cfg,org);seed(s);return s
@app.get('/api/launch-identity')
def launch_identity(request:Request):
    guard(request)
    return Response(content=json.dumps({'release':os.getenv('GRIDSENTRA_RELEASE','GS-UNIFIED-2026-12-10-R2'),'session':os.getenv('GRIDSENTRA_SESSION_TOKEN',''),'root':str(ROOT)}),media_type='application/json',headers={'Cache-Control':'no-store'})
@app.get('/api/orgs')
def orgs(request:Request):
    guard(request);return [{'id':k,'name':v,'short':SHORT_NAMES.get(k,k)} for k,v in organisations(cfg).items()]
@app.get('/api/sites/{org}')
def site_list(org:str,request:Request):
    guard(request);return [{**s,'name':site_label(s['name'])} for s in store_for(org).rows(sites)]
@app.get('/api/twin/{org}/{site}')
def twin(org:str,site:str,request:Request,industrial:bool=False):
    guard(request);s=store_for(org)
    if not s.rows(sites,sites.c.id==site):raise HTTPException(404)
    ss=snapshot(s,site);base,edges=layout(industrial);key=f'sld_mapping:{site}:{industrial}'
    with s.tx() as c:
        mapping=json.loads(get_state(c,key,'{}'));custom=json.loads(get_state(c,key+':layout_v2','null'))
    aa={a['id']:a for a in ss['assets']}
    for a in aa.values():
        a['metrics'],a['measurement_basis']=readings(a,ss['now'],cfg.stale_seconds,cfg.source)
        a['category_label']=EQUIPMENT[a['category']]['label']
    return {**ss,'source':cfg.source,'stale':cfg.stale_seconds,'nodes':(custom or [base,edges])[0],'edges':(custom or [base,edges])[1],'mapping':{n[0]:mapping.get(n[0],asset_id(org,site,n[1],n[2])) for n in base},'custom':bool(custom)}
@app.post('/api/layout/{org}/{site}')
async def save(org:str,site:str,request:Request,industrial:bool=False):
    guard(request);s=store_for(org)
    if not s.rows(sites,sites.c.id==site):raise HTTPException(404)
    data=await request.json()
    try: result=validate_layout(data['nodes'],data['edges'],layout(industrial)[0])
    except (ValueError,KeyError,TypeError,IndexError):raise HTTPException(400,'Invalid topology')
    with s.tx() as c:put_state(c,f'sld_mapping:{site}:{industrial}:layout_v2',json.dumps(result));log(c,'Local Engineer','Edit twin topology',site)
    return {'saved':True}
from sqlalchemy import select
from gridsentra.db import asset_limits
from gridsentra.presentation import selected_presentation, photo_path, photo_data
from gridsentra.intelligence import health
from gridsentra import reports
from fastapi.responses import Response
import csv, io
@app.get('/api/equipment/{org}/{site}/{asset}')
def equipment(org:str,site:str,asset:str,request:Request):
    guard(request); st=store_for(org); ss=snapshot(st,site)
    a=next((a for a in ss['assets'] if a['id']==asset),None)
    if not a:raise HTTPException(404)
    a['metrics'],a['measurement_basis']=readings(a,ss['now'],cfg.stale_seconds,cfg.source)
    a['category_label']=EQUIPMENT[a['category']]['label']
    photo_key=a['category']
    if org=='INDUSTRIAL' and photo_key=='transformer': photo_key='industrial_step_down' if asset.endswith('-001') else 'industrial_step_up'
    if org=='INDUSTRIAL' and photo_key=='inverter' and asset.endswith('-002'):photo_key='pcs'
    meta=selected_presentation(a); ids={p['id']:p['code'] for p in a['points'] if p['code'] in meta['trend']}
    with st.engine.connect() as c:
        history=[{**dict(r),'code':ids[r['point']]} for r in c.execute(select(samples).where(samples.c.point.in_(list(ids)),samples.c.observed>=ss['now']-3600,samples.c.quality=='Good').order_by(samples.c.observed)).mappings()]
    return {'asset':a,'presentation':meta,'history':history,'health':health(a,st.rows(asset_limits),ss['now'],cfg.stale_seconds),'photo':'/equipment-media/'+photo_key+'.png' if (ROOT/'media/equipment'/ (photo_key+'.png')).exists() else None,'workorders':[w for w in ss['workorders'] if w['asset']==asset],'alerts':[w for w in ss['alerts'] if w['asset']==asset]}
@app.get('/api/report/{org}/{site}/{kind}')
def report(org:str,site:str,kind:str,request:Request):
    guard(request);st=store_for(org); rows=st.rows(sites,sites.c.id==site)
    if not rows:raise HTTPException(404)
    ss=snapshot(st,site); source='Simulated acquisition' if cfg.source=='demo' else 'Gateway acquisition'
    if kind=='csv':
        b=io.StringIO(); rr=reports.rows(ss); fields=['Acquisition', 'Equipment','Asset_ID','Category','Condition','Data_quality','Sample_age_s']; w=csv.DictWriter(b,fieldnames=fields);w.writeheader();w.writerows([{'Acquisition':source,**r} for r in rr]); data=b.getvalue(); mime='text/csv'
    elif kind in ('pdf','xlsx','docx'):
        fn={'pdf':reports.pdf,'xlsx':reports.xlsx,'docx':reports.word}[kind];data=fn(ss,rows[0]['name'],source,organisation=organisations(cfg)[org],logo=report_logo(cfg.data,org));mime={'pdf':'application/pdf','xlsx':'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet','docx':'application/vnd.openxmlformats-officedocument.wordprocessingml.document'}[kind]
    else:raise HTTPException(404)
    return Response(data,media_type=mime,headers={'Content-Disposition':f'attachment; filename="gridsentra-condition.{kind}"'})
app.mount('/equipment-media',StaticFiles(directory=ROOT/'media/equipment'),name='equipment-media')
app.mount('/',StaticFiles(directory=ROOT/'webui',html=True),name='web')
