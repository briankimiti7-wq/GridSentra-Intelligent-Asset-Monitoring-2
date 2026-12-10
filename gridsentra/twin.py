"""Reference SLDs; electrical connectivity is illustrative, never a switching authority."""
import json
from .live_twin import metrics
from html import escape
from sqlalchemy import select
from .db import assets,sites,points,get_state,put_state
from .catalogue import PARAMETERS
IND='INDUSTRIAL'
# key, category, number, label, x, y
GEN=[('t','turbine',1,'Turbine',55,160),('g','generator',1,'Generator 11 kV',160,160),('gc','breakers',11,'Generator CB',265,160),('tx','transformer',1,'Step-up 11/132 kV',370,160),('b','busbar',1,'132 kV bus',475,160),('ct','ctvt',1,'CT',580,160),('vt','ctvt',2,'VT',580,300),('iso','disconnector',1,'Isolator',685,160),('cb','breakers',12,'Line CB',790,160),('line','line',1,'132 kV line',895,160),('rc','breakers',13,'Receiving CB',1000,160),('rt','transformer',5,'132/33 kV TX',1105,160),('db','busbar',2,'33 kV bus',1210,160),('f1','feeder',1,'Feeder 1',1330,90),('f2','feeder',2,'Feeder 2',1330,230)]
INDUSTRIAL=[('pv','solar',1,'Solar PV array',65,85),('inv','inverter',1,'PV inverter',195,85),('pt','transformer',2,'PV 0.69/33 kV',325,85),('pc','breakers',2,'PV breaker',455,85),('grid','grid',1,'Utility 33 kV',65,250),('iso','disconnector',1,'Grid isolator',195,250),('ct','ctvt',1,'Grid CT',325,250),('gc','breakers',1,'Grid breaker',455,250),('b','busbar',1,'33 kV bus',570,170),('vt','ctvt',2,'Bus VT',570,350),('tx','transformer',1,'33/11 kV TX',700,170),('lb','busbar',2,'11 kV bus',830,170),('bat','bess',1,'Battery storage',650,420),('pcs','inverter',2,'Battery PCS',780,420),('bt','transformer',3,'PCS 0.69/11 kV',910,420),('bc','breakers',3,'BESS breaker',1040,420),('f1','feeder',1,'Process feeder',1040,75),('f2','feeder',2,'Utilities feeder',1040,170),('f3','feeder',3,'Services feeder',1040,265)]
GEN_EDGES=[('t','g'),('g','gc'),('gc','tx'),('tx','b'),('b','ct'),('b','vt'),('ct','iso'),('iso','cb'),('cb','line'),('line','rc'),('rc','rt'),('rt','db'),('db','f1'),('db','f2')]
IND_EDGES=[('pv','inv'),('inv','pt'),('pt','pc'),('pc','b'),('grid','iso'),('iso','ct'),('ct','gc'),('gc','b'),('b','vt'),('b','tx'),('tx','lb'),('bat','pcs'),('pcs','bt'),('bt','bc'),('bc','lb'),('lb','f1'),('lb','f2'),('lb','f3')]
def layout(industrial):
    if industrial:
        return INDUSTRIAL+[('dg','diesel',1,'Standby diesel',65,420),('ats','ats',1,'Transfer switch',195,420),('dc','breakers',4,'Standby breaker',325,420)], [e for e in IND_EDGES if e!=('tx','lb')]+[('tx','ats'),('dg','dc'),('dc','ats'),('ats','lb')]
    return GEN[:10], [e for e in GEN_EDGES if e[0] in {n[0] for n in GEN[:10]} and e[1] in {n[0] for n in GEN[:10]}]

def asset_id(org,site,cat,num):return f'{org}-{site}-{cat.upper()}-{num:03}'
def seed_twins(store):
    if store.config.source!='demo':return
    if store.org not in ('KENGEN',IND):return
    with store.tx() as c:
        if get_state(c,'twin_seed_v2'):return
        if store.org==IND and not c.execute(select(sites.c.id).where(sites.c.id=='HYBRID')).first():c.execute(sites.insert().values(id='HYBRID',name='Hybrid Solar & Grid Industrial Plant'))
        for site in c.execute(select(sites.c.id)).scalars().all():
            if store.org==IND and site!='HYBRID':continue
            for _,cat,num,label,_,_ in layout(store.org==IND)[0]:
                aid=asset_id(store.org,site,cat,num)
                if not c.execute(select(assets.c.id).where(assets.c.id==aid)).first():c.execute(assets.insert().values(id=aid,site=site,name=label,category=cat,passport=json.dumps({'verification':'Synthetic digital twin reference asset; not field verified','rating':label})))
                for p in PARAMETERS:
                    if p['group']!=cat:continue
                    if c.execute(select(points.c.id).where(points.c.id==aid+'.'+p['code'])).first():continue
                    c.execute(points.insert().values(id=aid+'.'+p['code'],asset=aid,code=p['code'],name=p['name'],kind=p['kind'],unit=p['unit'],baseline=str(p['value']),quality='Missing',source='demo',note=p['note']))
        put_state(c,'twin_seed_v2','1')
    return True

def resolve_event(event,snapshot):
    if isinstance(event,dict) and event.get('page')=='Equipment' and event.get('id') in {a['id'] for a in snapshot['assets']}:return event['id']

def render(org,site,snapshot,industrial,mapping=None,custom=None,stale=90,editing=False):
    nodes,edges=layout(industrial); nodes,edges=custom or (nodes,edges); positions={n[0]:n for n in nodes}; aa={a['id']:a for a in snapshot['assets']}; parts=[]
    for a,b in edges:
        x,y=positions[a][-2:]; X,Y=positions[b][-2:]; mid=(x+X)/2
        if a in ('b','db','lb') and b in ('vt','f1','f2','f3'):mid=x
        if a=='bc' and b=='lb':mid=X
        target=aa.get((mapping or {}).get(b,asset_id(org,site,positions[b][1],positions[b][2])))
        power=metrics(target,snapshot['now'],stale)['MW'] if target else None
        flow= a!='t' and b!='vt' and power is not None and abs(power)>0.1 and target['quality']=='Fresh'
        parts.append(f'<path d="M{x} {y} H{mid} V{Y} H{X}" stroke="#64748b" stroke-width="2.5" fill="none"'+(' stroke-dasharray="5 4"' if a=='t' else (' class="flow '+('reverse' if power<0 else '')+'"' if flow else ''))+'/>')
    symbols={'turbine':'<path d="M-24 -22 L15 -10 V10 L-24 22Z M15 0H29 M-16 -16L5 0L-16 16"/>','generator':'<circle r="23"/><text y="6" text-anchor="middle">G~</text>','breakers':'<rect x="-13" y="-15" width="26" height="30"/>','transformer':'<circle cx="-12" r="19"/><circle cx="12" r="19"/>','busbar':'<path d="M0 -55V55" stroke-width="7"/>','ctvt':'<circle r="15"/>','disconnector':'<path d="M-22 0H-12 M-12 0L12 -15 M12 0H22"/><circle cx="-12" r="3"/><circle cx="12" r="3"/>','line':'<path d="M-22 25L0 -30L22 25 M-16 10H16 M-12 -4H12 M-8 -15H8"/>','grid':'<path d="M-22 25L0 -30L22 25 M-16 10H16 M-12 -4H12 M-8 -15H8"/>','feeder':'<path d="M-25 0H25 M15 -9L25 0L15 9"/>','solar':'<rect x="-25" y="-17" width="50" height="34"/><path d="M-25 0H25 M-8 -17V17 M8 -17V17"/>','inverter':'<rect x="-23" y="-20" width="46" height="40"/><path d="M-23 20L23 -20"/><text x="-12" y="-3">=</text><text x="8" y="13">~</text>','bess':'<rect x="-23" y="-17" width="46" height="34"/><path d="M23 -7H29V7H23 M-12 0H0 M-6 -6V6 M8 0H18"/>'}
    for key,cat,num,label,x,y in nodes:
        aid=(mapping or {}).get(key,asset_id(org,site,cat,num)); a=aa.get(aid); color={'Normal':'#15803d','Warning':'#b45309','Critical':'#b91c1c'}.get(a['condition'] if a else '', '#94a3b8'); attr=f' data-asset="{escape(aid,quote=True)}" tabindex="0" role="button"' if a else ''
        sym=symbols.get(cat, '<rect x="-22" y="-18" width="44" height="36"/><text y="5" text-anchor="middle">'+('ATS' if cat=='ats' else 'DG')+'</text>'); sym='<path d="M0 -85V85" stroke-width="7"/>' if cat=='busbar' else sym; sym='<circle cy="-8" r="12"/><circle cy="8" r="12"/><path d="M0 20V27 M-12 27H12 M-8 32H8"/>' if key=='vt' else sym
        mask='transparent' if cat=='busbar' else 'white'
        p=next((p for p in a['points'] if p['kind']=='M' and p['quality']=='Good' and p['observed'] and snapshot['now']-p['observed']<=stale),None) if a else None; reading=(str(p['value'])+' '+p['unit']) if p and p['value'] is not None else 'No reading'; status=(a['condition']+' / '+a['quality']) if a else 'Unmapped'
        m=metrics(a,snapshot['now'],stale) if a else {}; reading += ' | '+ ' · '.join(f'{m[k]:.2f} {k}' for k in ('MW','MVAr','A') if m.get(k) is not None) if m.get('MW') is not None else ''
        parts.append(f'<g data-node="{key}" transform="translate({x} {y})"{attr}><rect x="-43" y="-34" width="86" height="68" rx="5" fill="{mask}" stroke="none"/><g stroke="#153b79" stroke-width="2.5" fill="none">{sym}</g><circle cx="32" cy="-24" r="5" fill="{color}"/><text y="49" text-anchor="middle">{escape(label)}</text><text y="64" text-anchor="middle" class="small">{escape(status)}</text><text y="78" text-anchor="middle" class="small">{escape(reading)}</text><title>{escape(a["name"] if a else label)} — {escape(aid)}</title></g>')
    width=max(1100,max(n[-2] for n in nodes)+100); height=max(525,max(n[-1] for n in nodes)+100)
    return f'''<!doctype html><html><style>.flow{{stroke:#2563eb;stroke-dasharray:8 12;animation:flow 1s linear infinite}}.reverse{{animation-direction:reverse}}@keyframes flow{{to{{stroke-dashoffset:-40}}}}body{{font:14px system-ui;color:#153b79;margin:0}}svg{{width:100%;min-width:{width}px}}text{{fill:#153b79;stroke:none;font:12px system-ui}}.small{{font-size:10px}}[data-asset]{{cursor:pointer}}[data-asset]:hover>rect,[data-asset]:focus>rect{{stroke:#2563eb;stroke-width:2}}.scroll{{overflow:auto}}</style><body><button onclick="zoom(1.2)">Zoom +</button> <button onclick="zoom(0.83)">Zoom −</button> <button onclick="document.querySelector('svg').style.width='100%'">Fit</button> <p>REFERENCE SLD • Click any mapped symbol • Grey lines indicate connectivity only; animated lines indicate downstream signed meter reading, not verified energisation</p><div class="scroll"><svg viewBox="0 0 {width} {height}">{''.join(parts)}</svg></div><p>Condition dots: green normal · amber warning · red critical · grey unknown. Not energisation or switching status.</p><script>let n=0;function zoom(f){{let s=document.querySelector('svg');s.style.width=(s.getBoundingClientRect().width*f)+'px'}}function openAsset(el){{parent.postMessage({{isStreamlitMessage:true,type:'streamlit:setComponentValue',value:{{page:'Equipment',id:el.dataset.asset,event:Date.now()+'-'+(++n)}}}},'*')}}document.querySelectorAll('[data-asset]').forEach(el=>{{el.onclick=()=>openAsset(el);el.onkeydown=e=>{{if(e.key==='Enter'||e.key===' '){{e.preventDefault();openAsset(el)}}}}}});if({str(editing).lower()}){{let svg=document.querySelector('svg');document.querySelectorAll('[data-node]').forEach(el=>{{el.onpointerdown=e=>{{e.preventDefault();el.setPointerCapture(e.pointerId);el.onpointerup=ev=>{{let pt=svg.createSVGPoint();pt.x=ev.clientX;pt.y=ev.clientY;pt=pt.matrixTransform(svg.getScreenCTM().inverse());parent.postMessage({{isStreamlitMessage:true,type:'streamlit:setComponentValue',value:{{move:el.dataset.node,x:pt.x,y:pt.y,event:Date.now()}}}},'*');el.onpointerup=null}}}};el.onclick=null}})}};parent.postMessage({{isStreamlitMessage:true,type:'streamlit:setFrameHeight',height:document.documentElement.scrollHeight}},'*');</script></body></html>'''
