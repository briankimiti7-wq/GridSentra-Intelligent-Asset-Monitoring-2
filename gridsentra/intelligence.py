"""Conservative engineering screening; not certified equipment limits."""
import math
import numpy as np

def health(asset, limits, now, stale):
    approved={r['point']:r for r in limits if r['status']=='Approved'}
    scores=[]; details=[]
    for p in asset['points']:
        r=approved.get(p['id'])
        if not r or p['quality']!='Good' or p['observed'] is None or now-p['observed']>stale:continue
        try:
            v=float(p['value']); w=float(r['warning']); c=float(r['critical']); recovery=float(r['recovery'])
            if not all(map(math.isfinite,(v,w,c,recovery))) or c==recovery:continue
            score=float(np.clip(100*(c-v)/(c-recovery),0,100));scores.append(score);details.append({'parameter':p['name'],'score':round(score,1),'limit_version':r['version']})
        except (ValueError,TypeError):continue
    expected=sum(p['kind']!='S' for p in asset['points']); coverage=len(scores)/max(1,expected)
    score=round(float(np.mean(scores)),1) if scores and coverage>=.7 else None
    if asset['condition']=='Critical':score=min(score,29) if score is not None else None
    return {'score':score,'coverage':round(coverage*100,1),'condition':'Critical' if asset['condition']=='Critical' else 'Insufficient evidence' if score is None else 'Excellent' if score>=85 else 'Good' if score>=70 else 'Fair' if score>=50 else 'Poor' if score>=30 else 'Critical','details':details}

def dga(values):
    keys=('h2','co','ch4','c2h6','c2h4','c2h2')
    v={k:float(values[k]) for k in keys}
    if any(not math.isfinite(x) or x<0 for x in v.values()):raise ValueError('Gas concentrations must be finite and nonnegative')
    total=sum(v[k] for k in ('ch4','c2h4','c2h2'))
    ratio=lambda a,b:v[a]/v[b] if v[b]>0 else None
    return {'TDCG ppm':sum(v.values()),'Duval coordinates %':{k:100*v[k]/total for k in ('ch4','c2h4','c2h2')} if total else None,'CH4/H2':ratio('ch4','h2'),'C2H2/C2H4':ratio('c2h2','c2h4'),'C2H4/C2H6':ratio('c2h4','c2h6')}

def thermal(hotspot, ambient, hours):
    if not all(math.isfinite(x) for x in (hotspot,ambient,hours)) or hotspot<=-273 or hours<0:raise ValueError('Invalid thermal input')
    factor=math.exp(15000/383-15000/(hotspot+273))
    return {'Hot spot rise K':hotspot-ambient,'Relative ageing factor (110°C reference)':factor,'Equivalent ageing hours':factor*hours}

def forecast(values, method='Linear regression', horizon=10):
    y=np.asarray(values,dtype=float)
    if len(y)<20 or not np.isfinite(y).all():raise ValueError('At least 20 finite, regularly spaced observations required')
    if not 1<=horizon<=100:raise ValueError('Invalid horizon')
    x=np.arange(len(y)); future=np.arange(len(y),len(y)+horizon)
    if method=='Moving average':return np.repeat(y[-5:].mean(),horizon)
    if method=='Linear regression':return np.polyval(np.polyfit(x,y,1),future)
    if method=='Exponential smoothing':
        from statsmodels.tsa.holtwinters import ExponentialSmoothing
        return ExponentialSmoothing(y,trend='add').fit().forecast(horizon)
    if method=='ARIMA':
        from statsmodels.tsa.arima.model import ARIMA
        return ARIMA(y,order=(1,1,0)).fit().forecast(horizon)
    raise ValueError('Unknown method')

def anomalies(values):
    from sklearn.ensemble import IsolationForest
    y=np.asarray(values,dtype=float)
    if len(y)<30 or not np.isfinite(y).all():raise ValueError('At least 30 finite observations required')
    return IsolationForest(random_state=42,contamination='auto').fit_predict(y.reshape(-1,1))==-1
