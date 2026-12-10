"""Presentation-only engineering scenarios. Never substitutes for gateway data."""
import math,json,re
from .live_twin import fresh_value,metrics

def readings(a,now,stale,source):
    c=a['category']; name=a['name'].lower(); f=lambda k:fresh_value(a,k,now,stale)
    raw=metrics(a,now,stale)
    ac={'transformer','generator','line','feeder','grid','inverter','diesel','busbar','breakers','ats','disconnector','cable','capacitor','reactor'}
    if c not in ac:
        return {p['name']+(f" ({p['unit']})" if p['unit'] else ''):f(p['code']) for p in a['points'] if p['kind']=='M'}, 'Measured tags' if source!='demo' else 'Simulated sensor tags'
    keys=['MW','MVAr','A','kV','MVA','Loading %','Voltage THD %','Current THD %']
    if source!='demo' or a['quality']!='Fresh':return {k:raw[k] for k in keys}, 'Gateway / unavailable tags' if source!='demo' else 'Simulated data unavailable or stale'
    industrial=a['id'].startswith('INDUSTRIAL-'); n=int(a['id'].rsplit('-',1)[-1]) if a['id'].rsplit('-',1)[-1].isdigit() else 1
    v=33 if industrial else 132; r=25 if industrial else 200; load=.74; pf=.95
    if c=='transformer':
        if industrial: v,lv,r={1:(33,11,25),2:(.69,33,12.5),3:(.69,11,6)}.get(n,(33,11,25))
        else:v,lv,r=(11,132,200) if n==1 else (132,33,100)
    elif c=='generator':v,r=11,200
    elif c=='diesel':v,r,load=11,10,0
    elif c=='inverter':v,r,load=.69,10 if n==1 else 5,.65 if n==1 else .24
    elif c=='feeder':v,r,load=11 if industrial else 33,8,.75
    elif c in ('capacitor','reactor'):r,load,pf=10,.8,0
    elif c=='ats':v=11
    elif c=='breakers' and not industrial and n==11:v=11
    if industrial and c=='busbar' and n==2:v=11
    if industrial and c=='breakers' and n in (3,4):v=11
    if industrial and c=='breakers' and n==4:load=0
    try: passport=json.loads(a.get('passport') or '{}')
    except (ValueError,TypeError):passport={}
    def positive(k,default):
        try:x=float(passport.get(k,default));return x if math.isfinite(x) and x>0 else default
        except (ValueError,TypeError):return default
    r=positive('rating_mva',r);v=positive('rated_kv',v)
    if c=='transformer':lv=positive('secondary_kv',lv)
    if c=='transformer' and f('load') is not None:load=max(0,f('load')/100)
    if a['condition']=='Warning':load=max(load,.9) if load else 0
    if a['condition']=='Critical':load=max(load,1.05) if load else 0
    if c=='breakers' and any(p['code']=='breaker_position' and p['value']=='Open' for p in a['points']):load=0
    s=r*load;p=s*pf;q=s*math.sqrt(1-pf*pf)
    if c=='capacitor':q=-q
    if c=='inverter' and n==2:p=-p;q=-q
    out={'MW':p,'MVAr':q,'A':s*1000/(math.sqrt(3)*v),'kV':v,'MVA':s,'Loading %':load*100,'Voltage THD %':1.8,'Current THD %':3.2 if load else 0,'Power factor':pf if load else None,'Frequency (Hz)':50,'Scenario rating (MVA)':r}
    if c=='transformer':out.update({'Secondary voltage (kV)':lv,'Secondary current (A)':s*1000/(math.sqrt(3)*lv)})
    return out,'Illustrative operating scenario; assumed ratings unless configured; not a solved network'
