from pathlib import Path
import base64, json, time, os
from html import escape
import streamlit as st
import streamlit.components.v1 as components
import pandas as pd
import plotly.graph_objects as go
from sqlalchemy import select
from gridsentra.config import Config,ROOT
from gridsentra.db import Store,sites,assets,points,samples,alerts,workorders,audit,state,get_state
from gridsentra.service import *
from gridsentra.auth import login
from gridsentra.signal_path import render as render_signal_path
from gridsentra.reports import rows as report_rows,xlsx,pdf,word
from gridsentra.presentation import EQUIPMENT,photo_data,photo_path,select_overview_asset,selected_presentation
from gridsentra.animations import animation_html
from gridsentra.services_content import SERVICES
from gridsentra.service_animations import WALKTHROUGHS,service_animation_html
from gridsentra.ui_assets import selected_photo,asset_files_ui,asset_limits_ui
from gridsentra.ui_operations import topology_ui,escalation_ui,escalation_settings_ui,calibration_ui,backups_ui
from gridsentra.limits import calibration_reminders
from gridsentra.escalation import deadline_rows

from gridsentra.upgrade_ui import *
from gridsentra.registry import organisations
from gridsentra.branding import SHORT_NAMES,site_label,report_logo

st.set_page_config(page_title='GridSentra | Site Operations',page_icon='⚡',layout='wide',initial_sidebar_state='expanded')
st.markdown('<style>'+(ROOT/'gridsentra/theme.css').read_text(encoding='utf-8')+'</style>',unsafe_allow_html=True)
try:cfg=Config.load()
except Exception as exc:st.error(str(exc));st.stop()
if cfg.mode=='laptop' and st.get_option('server.address') not in ('127.0.0.1','localhost','::1'):
    st.error('Laptop mode requires server.address=127.0.0.1. Use authenticated site mode for network access.');st.stop()
ORG_NAMES=organisations(cfg)
if cfg.mode=='laptop':actor={'name':'Local Engineer','role':'admin','organisations':list(ORG_NAMES)}
else:
    actor=st.session_state.get('actor')
    if not actor:
        st.markdown('<div class="login-brand">ϟ GridSentra</div><div class="login-intro">Electrical Asset Performance Management (APM) &amp; Condition Monitoring Platform</div>',unsafe_allow_html=True)
        st.title('GRIDSENTRA · Site access')
        with st.form('login'):
            username=st.text_input('Username');password=st.text_input('Password',type='password')
            if st.form_submit_button('Sign in',type='primary'):
                actor=login(cfg,username,password)
                if actor:st.session_state.actor=actor;st.rerun()
                else:st.error('Sign-in failed.')
        st.stop()
    # Refresh server-side grants on every rerun; disabled users lose access immediately.
    users=cfg.users();matching=[users[actor['username']]] if actor.get('username') in users else []
    if not matching:st.session_state.pop('actor',None);st.rerun()
    actor={**actor,'role':matching[0]['role'],'organisations':matching[0]['organisations']}
if actor['role']=='superadmin':actor={**actor,'organisations':list(ORG_NAMES)}
allowed=[x for x in ORG_NAMES if x in actor['organisations']]
if not allowed:st.error('No organisation is assigned to this user.');st.stop()
qr_pair=(str(st.query_params.get('org','')),str(st.query_params.get('asset','')))
if all(qr_pair) and st.session_state.get('consumed_qr')!=qr_pair:
    if qr_pair[0] in allowed:
        st.session_state.organisation=qr_pair[0];st.session_state.pending_qr=qr_pair
    else:st.error('This QR code is outside your organisation access.');st.session_state.consumed_qr=qr_pair
@st.cache_resource
def get_store(config,org):
    store=Store(config,org);seed(store);return store
@st.cache_data
def equipment_image(category):return photo_data(category)
PAGE_NAMES=['Overview','Equipment','Alerts','Trends','Reports','Maintenance','Settings','Showcase','Equipment Animations','Services','Single-line','Ask GridSentra','Health','Diagnostics','Predictive','Digital Twin']
if 'page' not in st.session_state:st.session_state.page='Overview'
def navigate(page,identifier=''):
    if page not in PAGE_NAMES:return
    st.session_state.page=page
    if identifier:
        st.session_state.target=identifier
        if 'organisation' in st.session_state and 'scope' in st.session_state:
            o,si=st.session_state.scope
            st.session_state.pop('route_category_'+page+'_'+o+'_'+si,None)
    st.rerun()
st.markdown(f'<div class="mast"><div class="brand"><b><img width="30" src="data:image/svg+xml;base64,{base64.b64encode((ROOT/"media/gridsentra.svg").read_bytes()).decode()}"></b> GridSentra <span>Electrical Asset Performance Management (APM) &amp; Condition Monitoring Platform</span></div><div class="edition">{"LAPTOP EDITION" if cfg.mode=="laptop" else "SITE WORKSPACE"} &nbsp; │ &nbsp; {escape(actor["name"])} ▾</div></div>',unsafe_allow_html=True)
groups={'Operations Centre':['Overview'],'Asset Management':['Equipment','Health'],'Condition Monitoring':['Diagnostics','Trends'],'Substation Digital Twin':['Digital Twin','Single-line'],'Predictive Maintenance':['Predictive'],'Maintenance Management System':['Maintenance'],'Alarm & Event Management':['Alerts'],'Engineering Reports':['Reports'],'System Administration':['Settings','Equipment Animations','Services','Showcase']}
labels={'Overview':'Dashboard','Equipment':'Asset register','Health':'Asset health index','Diagnostics':'Engineering diagnostics','Trends':'Historical trends','Digital Twin':'Interactive digital twin','Single-line':'Site single-line editor','Maintenance':'Maintenance workspace','Alerts':'Alarms and events','Reports':'Report centre','Settings':'Workspace settings'}
with st.sidebar:
    st.markdown('### ⚡ GridSentra')
    for i,(label,pages) in enumerate(groups.items()):
        with st.expander(label,expanded=st.session_state.page in pages):
            for name in pages:
                if st.button(labels.get(name,name),key='sidebar_'+name,width='stretch',type='primary' if st.session_state.page==name else 'secondary'):navigate(name)
    if st.button('Ask GridSentra',key='sidebar_ai',width='stretch'):navigate('Ask GridSentra')
ctx=st.columns([1,1,2.1,1])
org=ctx[0].selectbox('Organisation',allowed,format_func=lambda x:SHORT_NAMES.get(x,x),key='organisation')
try:store=get_store(cfg,org)
except Exception as exc:
    st.error('Cannot open the organisation database. Check .env, database availability and optional driver installation. No fallback database was created.')
    st.caption('Error type: '+type(exc).__name__);st.stop()
site_rows=store.rows(sites);site_names={x['id']:site_label(x['name']) for x in site_rows}
pending_qr=st.session_state.get('pending_qr')
if pending_qr and pending_qr[0]==org:
    mapped=store.rows(assets,assets.c.id==pending_qr[1])
    if mapped:st.session_state['site_'+org]=mapped[0]['site']
if not site_names:
    st.title('Register the first substation');registration_ui(cfg,{**actor,'role':'superadmin'} if cfg.mode=='laptop' else actor,store);st.stop()
site=ctx[1].selectbox('Substation',list(site_names),format_func=lambda x:site_names[x],key='site_'+org)
st.markdown('#### '+ORG_NAMES[org]+' · '+site_names[site])
search=ctx[2].text_input('Search equipment, tags or alerts',placeholder='Equipment name, asset ID, tag or alert condition…',key='global_search')
if ctx[3].button('Ask GridSentra',width='stretch'):navigate('Ask GridSentra')
if st.session_state.get('scope')!=(org,site):st.session_state.scope=(org,site);st.session_state.pop('target',None)
if pending_qr and pending_qr[0]==org:
    if mapped:st.session_state.target=pending_qr[1];st.session_state.page='Equipment'
    else:st.warning('The equipment in this QR code was not found.')
    st.session_state.consumed_qr=pending_qr;st.session_state.pop('pending_qr',None)
if search:
    if search.startswith('GRIDSENTRA:'):search=search.split(':',2)[-1]
    ss=snapshot(store,site);q=search.casefold();matches=[a for a in ss['assets'] if q in (a['name']+' '+a['id']+' '+a['category']).casefold() or any(q in (p['name']+' '+p['code']).casefold() for p in a['points'])]
    for a in ss['alerts']:
        if q in a['title'].casefold() and a['asset'] not in {x['id'] for x in matches}:matches.append(next(x for x in ss['assets'] if x['id']==a['asset']))
    st.caption(f'{len(matches)} matching assets in {site_names[site]}')
    if matches:
        chosen=st.selectbox('Search results',matches,format_func=lambda a:a['name']+' · '+a['id'])
        if st.button('Open search result'):navigate('Equipment',chosen['id'])

component=components.declare_component('gridsentra_overview',path=str(ROOT/'frontend'))
@st.fragment(run_every='15s')
def overview():
    ss=snapshot(store,site)
    selection_key=f'overview_asset_{org}_{site}'
    selected=select_overview_asset(ss['assets'],st.session_state.get(selection_key))
    meta=selected_presentation(selected);hist=[]
    if selected:
        ps={p['id']:p['code'] for p in selected['points'] if p['code'] in meta['trend']}
        with store.engine.connect() as c:
            hist=[{**dict(r),'code':ps[r['point']]} for r in c.execute(select(samples).where(samples.c.point.in_(list(ps)),samples.c.observed>=time.time()-3600,samples.c.quality=='Good').order_by(samples.c.observed)).mappings()]
    photo,note=selected_photo(store,selected) if selected else ('','')
    payload={**ss,'selected':selected,'history':hist,'image':photo,'photo_note':note,
             'presentation':meta,'categories':[{'id':k,'label':v['label']} for k,v in EQUIPMENT.items()],
             'source':'Reference measurements · not field verified' if cfg.source=='demo' else 'UTC acquisition / EAT display',
             'fresh':time.time()-ss['heartbeat']<45,'database':'PostgreSQL' if cfg.database_url else 'SQLite'}
    event=component(data=payload,key=f'overview-{org}-{site}',default=None)
    if event and event.get('event')!=st.session_state.get('last_component_event'):
        st.session_state.last_component_event=event.get('event')
        scoped_ids={a['id'] for a in ss['assets']}
        if event.get('action')=='select_asset' and event.get('id') in scoped_ids:
            st.session_state[selection_key]=event['id'];st.rerun(scope='app')
        elif event.get('page') in PAGE_NAMES:
            target=event.get('id','')
            if event['page'] in ('Equipment','Trends') and target and target not in scoped_ids:return
            st.session_state.page=event['page'];st.session_state.target=target;st.rerun(scope='app')

ss=snapshot(store,site)
def select_asset():
    target=st.session_state.get('target')
    category_key='category_'+st.session_state.page+'_'+org+'_'+site
    route_key='route_'+category_key
    prefix='asset_'+st.session_state.page+'_'+org+'_'+site+'_'
    if target and target!=st.session_state.get(route_key) and any(a['id']==target for a in ss['assets']):
        st.session_state[category_key]='all'
        for key in list(st.session_state):
            if key.startswith(prefix):del st.session_state[key]
        st.session_state[route_key]=target
    category=st.selectbox('Equipment category',['all']+list(CATEGORIES),format_func=lambda x:'All equipment' if x=='all' else CATEGORIES[x][0],key=category_key)
    available=[a for a in ss['assets'] if category=='all' or a['category']==category]
    ids=[a['id'] for a in available]
    if not ids:st.info('No equipment in this category');st.stop()
    target=st.session_state.get('target');idx=ids.index(target) if target in ids else 0
    aid=st.selectbox('Select equipment',ids,index=idx,format_func=lambda id:next(a['name']+' · '+a['id'] for a in available if a['id']==id),key='asset_'+st.session_state.page+'_'+org+'_'+site+'_'+category)
    return next(a for a in available if a['id']==aid)
def measured_grid(ps):
    cards=[]
    for p in ps:
        quality_text=quality([p],time.time(),cfg.stale_seconds);value=p['value'] if p['value'] is not None else '—'
        cards.append(f'<div class="reading"><div class="label">{escape(p["name"])}</div><strong>{escape(value)}</strong> <small>{escape(p["unit"])}</small><div class="quality">{escape(quality_text)} · {escape(p["code"])}</div></div>')
    st.markdown('<div class="reading-grid">'+''.join(cards)+'</div>',unsafe_allow_html=True)
def safe_action(fn):
    try:fn();st.success('Saved.');st.rerun()
    except (ValueError,PermissionError) as exc:st.error(str(exc))
page=st.session_state.page
if page=='Overview':
    overview()
elif page=='Health':
    st.title('Asset health index');health_ui(store,ss)
elif page=='Diagnostics':
    diagnostics_ui(select_asset(),store)
elif page=='Predictive':predictive_ui(store,ss)
elif page=='Digital Twin':twin_ui(store,actor,site,ss,navigate)
elif page=='Equipment':
    st.title('Equipment')
    a=select_asset();st.subheader(a['name']);st.caption(a['id']+' · '+a['condition']+' · Data: '+a['quality'])
    picture,summary=st.columns([1,3])
    photo,note=selected_photo(store,a)
    picture.image(photo,width=200)
    summary.write(EQUIPMENT[a['category']]['operation'])
    summary.caption(note+' · confirm manufacturer and model in the asset passport.')
    tabs=st.tabs(['Measured quantities','Calculated indicators','Equipment states','Asset passport','Signal path','Files & QR','Limits & calibration'])
    with tabs[0]:
        pp=[p for p in a['points'] if p['kind']=='M'];st.caption(f'{len(pp)} measured quantities · values reflect the selected asset only');measured_grid(pp)
    with tabs[1]:
        pp=[p for p in a['points'] if p['kind']=='C'];measured_grid(pp)
        if a['category']=='transformer':
            vals={p['code']:float(p['value']) for p in a['points'] if p['value'] is not None and p['kind']=='M'}
            if a['quality']=='Fresh' and all(k in vals for k in ('top_oil','ambient')):st.metric('Top-oil rise over ambient',f"{vals['top_oil']-vals['ambient']:.1f} K");st.caption('Calculated: measured top-oil minus measured ambient temperature.')
            if all(k in vals for k in ('h2','co','ch4','c2h6','c2h4','c2h2')) and a['quality']=='Fresh':st.metric('Total combustible gases',f"{sum(vals[k] for k in ('h2','co','ch4','c2h6','c2h4','c2h2')):.1f} ppm");st.caption('Calculated gas sum; excludes CO₂. No diagnostic classification without approved site rules.')
        if not pp and a['category']!='transformer':st.info('No calculated indicators are configured for this category.')
    with tabs[2]:
        pp=[p for p in a['points'] if p['kind']=='S'];measured_grid(pp)
        if not pp:st.info('No equipment-state tags are mapped.')
    with tabs[3]:
        passport=json.loads(a['passport']);st.caption(passport.get('verification','Site asset record'))
        with st.form('passport'):
            updated={k:st.text_input(k.replace('_',' ').title(),value=passport.get(k,'')) for k in ('manufacturer','serial_number','rating','commissioned')}
            if st.form_submit_button('Save asset passport',disabled=actor['role'] not in ('admin','engineer','superadmin')):
                def save():
                    authorize(actor,org,('admin','engineer','superadmin'))
                    with store.tx() as c:c.execute(assets.update().where(assets.c.id==a['id']).values(passport=json.dumps({**passport,**updated})));log(c,actor['name'],'Update passport',a['id'])
                safe_action(save)
        st.caption('Data provenance: '+cfg.source+'. No field source is claimed until a gateway is configured and its timestamps are fresh.')
    with tabs[4]:
        if a['category']!='transformer':
            st.caption('Configured monitoring points; verify physical sensor paths on site.')
            st.dataframe(pd.DataFrame([{k:p[k] for k in ('code','name','kind','unit','note')} for p in a['points']]),hide_index=True)
        else:
            st.subheader('Transformer instrument paths')
            cabinet=next((asset for asset in ss['assets'] if asset['category']=='relays' and asset['id'].endswith(a['id'].rsplit('-',1)[-1])),None)
            cabinet_points=[p for p in (cabinet['points'] if cabinet else []) if p['code'].startswith('cabinet_')]
            path_points=a['points']+[p for p in cabinet_points if p['code'] not in {x['code'] for x in a['points']}]
            path_asset={**a,'points':[{**p,'quality':quality([p],time.time(),cfg.stale_seconds)} for p in path_points]}
            components.html(render_signal_path(path_asset),height=620,scrolling=True)
            if cabinet:st.caption('Cabinet environmental readings: '+cabinet['name']+' · '+cabinet['id'])
            st.markdown('''- **Tank DGA analyser:** oil intake → analyser → oil return to tank; digital measurements → cabinet RTU.
    - **Oil-moisture probe:** transformer oil port → 4–20 mA transmitter → cabinet analogue input.
    - **Fan tachometer:** fan speed sensor → pulse / frequency transmitter → cabinet input.
    - **Bushing-mounted CT:** CT secondary → metering IED (configured CT ratio) → cabinet network. CT secondary circuits require their designed shorting/test terminals.
    - **Analogue oil-temperature indicator:** bulb / capillary → local dial → fitted 4–20 mA transmitter → cabinet analogue input.
    - **Direct winding temperature:** fibre-optic probe → optical transmitter → cabinet input. A conventional thermal-image dial is a calculated estimate.
    - **Cabinet environmental sensors:** cabinet air-temperature RTD and relative-humidity sensor → cabinet RTU inputs (additional site tags; excluded from the transformer’s 20 measured quantities).
    - **Cabinet RTU / gateway:** read-only validated signals → organisation database → GRIDSENTRA overview and alerts.''')
            st.dataframe(pd.DataFrame([{k:p[k] for k in ('code','name','kind','unit','note')} for p in a['points']]),hide_index=True,width='stretch')
    with tabs[5]:asset_files_ui(store,actor,a)
    with tabs[6]:asset_limits_ui(store,actor,a)
    st.divider();st.subheader('Equipment health')
    st.dataframe(pd.DataFrame([{'Equipment':a['name'],'Asset ID':a['id'],'State':a['condition'],'Data quality':a['quality']} for a in ss['assets']]),hide_index=True,width='stretch')
elif page=='Single-line':topology_ui(store,actor,site,ss,navigate)
elif page=='Alerts':
    st.title('Alerts & response')
    with st.expander('Response deadlines & escalation inbox',expanded=True):escalation_ui(store,site)
    active=ss['alerts'];st.dataframe(pd.DataFrame([{k:a[k] for k in ('severity','equipment','title','status','owner','age')} for a in active]),hide_index=True,width='stretch')
    if active:
        ids=[a['id'] for a in active];target=st.session_state.get('target');aid=st.selectbox('Inspect alert',ids,index=ids.index(target) if target in ids else 0,format_func=lambda id:next(a['equipment']+' · '+a['title'] for a in active if a['id']==id))
        al=next(a for a in active if a['id']==aid)
        with st.expander('Rule evidence and history',expanded=True):
            st.json(json.loads(al['snapshot'] or '{}'));st.write('Status:',al['status'],' · Owner:',al['owner'] or 'Unassigned');st.write('Inspection:',al['finding'] or 'Not recorded');st.caption('Sustained recovery '+('started' if al['recovery_since'] else 'not yet verified'))
            events=store.rows(audit,audit.c.target==aid)
            if events:st.dataframe(pd.DataFrame(events),hide_index=True)
        with st.form('response'):
            action=st.selectbox('Action',['Assign','Acknowledge','Inspect','Resolve']);text=st.text_area('Assignee or inspection finding')
            if st.form_submit_button('Save response',type='primary',disabled=actor['role']=='viewer'):safe_action(lambda:alert_action(store,actor,aid,action,text))
        if st.button('Open equipment evidence'):navigate('Equipment',al['asset'])
    else:st.info('No active alerts. Missing or stale data does not establish healthy equipment.')
elif page=='Trends':
    st.title('Trends');a=select_asset();codes={p['id']:p for p in a['points'] if p['kind']!='S'}
    chosen=st.multiselect('Measurements',list(codes),default=list(codes)[:2],format_func=lambda id:codes[id]['name']+' ('+codes[id]['unit']+')')
    hours=st.select_slider('Time range (hours)',[1,6,24,72,168],value=1)
    with store.engine.connect() as c:rr=[dict(r) for r in c.execute(select(samples).where(samples.c.point.in_(chosen),samples.c.observed>=time.time()-hours*3600).order_by(samples.c.observed)).mappings()]
    if rr:
        frame=pd.DataFrame(rr);frame['Time (EAT)']=pd.to_datetime(frame.observed,unit='s',utc=True).dt.tz_convert('Africa/Nairobi');fig=go.Figure()
        for pid in chosen:
            subset=frame[frame.point==pid].copy();subset.loc[subset.quality!='Good','value']=None;fig.add_trace(go.Scatter(x=subset['Time (EAT)'],y=pd.to_numeric(subset.value),mode='lines',name=codes[pid]['name']+' ['+codes[pid]['unit']+']',connectgaps=False))
        for alert in ss['alerts']:
            if alert['asset']==a['id'] and alert['opened']>=time.time()-hours*3600:
                fig.add_vline(x=pd.to_datetime(alert['opened'],unit='s',utc=True).tz_convert('Africa/Nairobi'),line_dash='dot',line_color='#eaa640')
        fig.update_layout(template='plotly_white',paper_bgcolor='#FFFFFF',plot_bgcolor='#FFFFFF',font_color='#18253B',colorway=['#0755E9','#6941C6','#087F8C','#B45309'],xaxis_gridcolor='#E5EBF4',yaxis_gridcolor='#E5EBF4',height=430,xaxis_title='Time (EAT)',yaxis_title='Value (units in legend)',legend_orientation='h');st.plotly_chart(fig,width='stretch')
        st.caption('Only Good-quality numeric samples are plotted. Compare different units separately. Retention defaults to 7 days.')
        st.download_button('Download trend CSV',export_csv(frame.drop(columns=['Time (EAT)']).to_dict('records')),'gridsentra-trends.csv','text/csv')
    else:st.info('No samples in the selected period.')
elif page=='Maintenance':
    st.title('Maintenance Management System');draft_ui(store,actor,ss)
    calibration_ui(store,site)
    ww=store.rows(workorders);asset_ids={a['id'] for a in ss['assets']};ww=[w for w in ww if w['asset'] in asset_ids]
    st.dataframe(pd.DataFrame(ww),hide_index=True,width='stretch')
    if ww:
        ids=[w['id'] for w in ww];target=st.session_state.get('target');wid=st.selectbox('Work order',ids,index=ids.index(target) if target in ids else 0,format_func=lambda id:next(w['title'] for w in ww if w['id']==id));w=next(w for w in ww if w['id']==wid)
        with st.form('work'):
            status=st.selectbox('Status',['Open','In progress','Complete'],index=['Open','In progress','Complete'].index(w['status']));finding=st.text_area('Work performed / handover note',value=w['finding'] or '')
            if st.form_submit_button('Save work order',disabled=actor['role']=='viewer'):safe_action(lambda:work_action(store,actor,wid,status,finding))
    with st.expander('Create work order'):
        with st.form('create-work'):
            aa=st.selectbox('Asset',ss['assets'],format_func=lambda x:x['name']);title=st.text_input('Task');due=st.date_input('Due date');owner=st.text_input('Assigned to',value=actor['name'])
            if st.form_submit_button('Create',disabled=actor['role']=='viewer'):
                def create():
                    authorize(actor,org)
                    if len(title.strip())<5:raise ValueError('Enter a task description')
                    with store.tx() as c:
                        wid=uid();c.execute(workorders.insert().values(id=wid,asset=aa['id'],title=title,owner=owner,due=str(due),status='Open',finding=''));log(c,actor['name'],'Create work order',wid,title)
                safe_action(create)
    st.download_button('Download shift handover',export_csv([{k:w[k] for k in ('title','asset','owner','due','status','finding')} for w in ww if w['status']!='Complete']),'shift-handover.csv','text/csv')
elif page=='Reports':
    st.title('Reports');st.write('Selected scope: '+ORG_NAMES[org]+' / '+site_names[site]);source='Simulated data — not actual operational measurements' if cfg.source=='demo' else 'Configured gateway source'
    branding={'organisation':ORG_NAMES[org],'logo':report_logo(cfg.data,org)}
    st.caption('Reports include condition, data quality and sample age; they reflect the selected organisation and substation.')
    st.dataframe(pd.DataFrame(report_rows(ss)),hide_index=True,width='stretch');cols=st.columns(4)
    cols[3].download_button('Engineering Word',word(ss,site_names[site],source,**branding),'gridsentra-condition.docx','application/vnd.openxmlformats-officedocument.wordprocessingml.document')
    cols[0].download_button('Equipment CSV',export_csv(report_rows(ss)),'gridsentra-equipment.csv','text/csv',width='stretch')
    cols[1].download_button('Equipment Excel',xlsx(ss,site_names[site],source,**branding),'gridsentra-equipment.xlsx','application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',width='stretch')
    cols[2].download_button('Condition report PDF',pdf(ss,site_names[site],source,**branding),'gridsentra-condition.pdf','application/pdf',width='stretch')
elif page=='Settings':
    st.title('Workspace settings');registration_ui(cfg,{**actor,'role':'superadmin'} if cfg.mode=='laptop' else actor,store)
    with st.expander('Organisation report logo'):
        if actor['role'] in ('admin','superadmin'):
            uploaded=st.file_uploader('Approved organisation logo (PNG)',type=['png'],key='org_logo_'+org)
            if uploaded and st.button('Save organisation logo'):
                from PIL import Image
                from io import BytesIO
                try:
                    im=Image.open(BytesIO(uploaded.getvalue()));im.load();im.thumbnail((600,300));folder=cfg.data/'organisation_logos';folder.mkdir(parents=True,exist_ok=True);im.convert('RGBA').save(folder/(org+'.png'));st.success('Logo saved')
                except Exception:st.error('Invalid logo image')
        else:st.info('Administrator access required.')
    with st.expander('Scheduled backups and restore checks'):backups_ui(store,actor)
    escalation_settings_ui(store,actor,site)
    st.write('Database:', 'PostgreSQL' if cfg.database_url else 'SQLite · no database server installation');st.write('Acquisition mode:', 'Simulated data' if cfg.source=='demo' else 'Read-only gateway');st.write('Role:',actor['role']);st.write('Stale interval:',cfg.stale_seconds,'seconds')
    heartbeat=ss['heartbeat'];st.write('Collector:', 'Reporting' if time.time()-heartbeat<45 else 'Not reporting — start with START_GRIDSENTRA.bat or python launch.py')
    st.caption('The collector runs independently from browser sessions. The laptop launcher stops it when the application session ends.')
    if st.button('Open GRIDSENTRA showcase'):navigate('Showcase')
    if cfg.mode=='site' and st.button('Sign out'):st.session_state.pop('actor',None);st.rerun()
    with st.expander('Add equipment to this substation'):
        with st.form('add-asset'):
            cat=st.selectbox('Category',list(CATEGORIES),format_func=lambda k:CATEGORIES[k][0])
            number=int(st.number_input('Asset number',min_value=1,value=11,step=1))
            name=st.text_input('Equipment name')
            if st.form_submit_button('Add equipment',disabled=actor['role'] not in ('admin','engineer','superadmin')):safe_action(lambda:add_asset(store,actor,site,cat,number,name))
    if cfg.mode=='laptop' and cfg.source=='demo':
        with st.expander('Local fixture recovery'):
            st.caption('Changes the illustrative source only. No signal is sent to physical equipment. Let the collector record at least 60 seconds of recovery before resolving the alert.')
            aa=st.selectbox('Fixture asset',ss['assets'],format_func=lambda x:x['name'])
            if st.button('Apply healthy fixture values'):safe_action(lambda:demo_recovery(store,actor,aa['id']))
    with st.expander('Tag register'):
        st.dataframe(pd.DataFrame([{k:p[k] for k in ('id','asset','code','name','kind','unit','quality','source','observed')} for p in ss['points']]),hide_index=True,width='stretch')
        st.download_button('Download tag mapping template',export_csv([{'point':p['id'],'name':p['name'],'unit':p['unit'],'kind':p['kind'],'external_tag':'','scale':1,'offset':0} for p in ss['points']]),'tag-map.csv','text/csv')
    with st.expander('Audit trail'):
        if actor['role'] in ('admin','engineer','superadmin'):
            with store.engine.connect() as c:rr=[dict(r) for r in c.execute(select(audit).order_by(audit.c.at.desc()).limit(200)).mappings()]
            st.dataframe(pd.DataFrame(rr),hide_index=True,width='stretch')
        else:st.info('Audit access requires engineer or admin role.')
    st.info('PostgreSQL is enabled through .env. See DEPLOYMENT.md for the optional driver, three organisation databases, site users and gateway event format.')
elif page=='Equipment Animations':
    st.title('Equipment Animations')
    st.caption('Explore operating principles using realistic equipment images and animated mechanisms. Each explanation loops automatically.')
    a=select_asset()
    st.subheader(a['name'])
    st.caption(a['id']+' · recorded condition: '+a['condition']+' · data quality: '+a['quality'])
    if a['category'] in ('transformer','bushings','oltc','breakers','ctvt','arresters','relays','dc'):
        components.html(animation_html(a['category'],equipment_image(a['category'])),height=625,scrolling=True)
    else:st.info('Dedicated animation not yet available for this category.')
    links=st.columns(3)
    if links[0].button('Open this equipment information',type='primary'):navigate('Equipment',a['id'])
    if links[1].button('View this equipment trends'):navigate('Trends',a['id'])
    if links[2].button('Return to overview'):
        st.session_state[f'overview_asset_{org}_{site}']=a['id'];navigate('Overview')
elif page=='Services':
    st.title('Services we offer')
    st.write('See how each GRIDSENTRA service reduces manual checking, searching and follow-up work.')
    names=list(SERVICES)
    requested=st.selectbox('Selected service',names,key='service_details')
    components.html(service_animation_html(requested),height=490,scrolling=True)
    benefits=st.columns(2)
    with benefits[0]:
        with st.container(border=True):st.markdown('**The manual task**');st.write(WALKTHROUGHS[requested]['before'])
    with benefits[1]:
        with st.container(border=True):st.markdown('**How GRIDSENTRA makes it easier**');st.write(WALKTHROUGHS[requested]['after'])
    st.info(SERVICES[requested]['scope'])
    def choose_service(name):st.session_state.service_details=name
    for first in range(0,len(names),3):
        cols=st.columns(3)
        for i,name in enumerate(names[first:first+3]):
            data=SERVICES[name]
            with cols[i]:
                with st.container(border=True):
                    st.subheader(data['icon']+' '+name);st.write(data['summary'])
                    for item in data['deliverables']:st.markdown('• '+item)
                    st.button('View service details',key='service-'+name,width='stretch',on_click=choose_service,args=(name,))
    st.subheader('Prepare a service enquiry')
    with st.form('service-enquiry'):
        name=st.text_input('Your name');organisation=st.text_input('Organisation',value=ORG_NAMES[org]);email=st.text_input('Email');mobile=st.text_input('Mobile number');message=st.text_area('Site requirements')
        if st.form_submit_button('Prepare enquiry',type='primary'):
            if not name.strip() or '@' not in email or len(message.strip())<10:st.error('Enter your name, a valid email address and a description of at least 10 characters.')
            else:st.session_state.service_enquiry={'service':requested,'name':name,'organisation':organisation,'email':email,'mobile':mobile,'requirements':message,'substation':site_names[site]}
    if st.session_state.get('service_enquiry'):
        st.success('Enquiry draft ready. Download it to review and share with your service provider.')
        st.download_button('Download service enquiry',export_csv([st.session_state.service_enquiry]),'gridsentra-service-enquiry.csv','text/csv')
    st.caption('This prepares a local draft. No email or external message is sent.')
elif page=='Showcase':
    st.title('How GRIDSENTRA works')
    clip=base64.b64encode((ROOT/'media/gridsentra_intro.mp4').read_bytes()).decode()
    components.html('<video aria-label="GRIDSENTRA twenty-second introduction" autoplay muted loop playsinline style="width:100%;height:100%;object-fit:contain;background:#F3F6FB" src="data:video/mp4;base64,'+clip+'"></video>',height=600)
    st.caption('Read-only acquisition → validation → organisation storage → condition assessment → alerts → verified response.')
elif page=='Ask GridSentra':
    ai_ui(ss,cfg.source)
    st.title('Ask GridSentra');st.caption('Offline prepared-answer helper · reads this workspace only · no equipment controls')
    question=st.selectbox('How can I help?',['Explain this substation','Why is equipment Unknown?','How do I resolve an alert?','How do the measurements reach GRIDSENTRA?','How do I use PostgreSQL?','Where is the video?'])
    answers={'Explain this substation':f"{site_names[site]} has {len(ss['assets'])} configured assets, {ss['kpis'][1]} critical alerts, {ss['kpis'][2]} warnings and {ss['kpis'][3]} data-quality issues. Review acquisition settings before operational use. Open Alerts for evidence and response actions.",'Why is equipment Unknown?':'No fresh, valid evidence is available. Missing or stale data never establishes Normal condition. Investigate the sensor, gateway and timestamps. An existing fault remains visible until verified recovery.','How do I resolve an alert?':'Assign a responsible person, acknowledge the alert, record an inspection finding, correct the fault and wait for at least 60 seconds of fresh recovery evidence. Then select Resolve. Work-order completion alone does not resolve an alert.','How do the measurements reach GRIDSENTRA?':'In laptop mode the independent collector writes illustrative fixtures. Site mode reads append-only JSONL files produced by your read-only gateway, validates tags and UTC timestamps, rejects invalid samples and evaluates configured rules. No SCADA link is preconfigured.','How do I use PostgreSQL?':'Install the optional requirements-postgres.txt, create one database per organisation, set GRIDSENTRA_DATABASE_URL with the {organisation} placeholder, and restart. SQLite data is not automatically migrated. Follow DEPLOYMENT.md.','Where is the video?':'Open Settings → GRIDSENTRA showcase. The silent 20-second video loops automatically.'}
    st.write(answers[question])
    if st.button('Return to overview'):navigate('Overview')
if page!='Overview':st.markdown('<div class="footer">GRIDSENTRA · Equipment condition monitoring · '+'Electrical Asset Performance Management'+'</div>',unsafe_allow_html=True)
