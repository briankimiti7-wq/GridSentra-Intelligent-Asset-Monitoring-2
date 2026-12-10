"""Read-only twin calculations and validated layout persistence."""
import math

def validate_layout(nodes,edges,original):
    allowed={n[0]:n for n in original}; seen=set(); result=[]
    for n in nodes:
        k=n[0]
        if k not in allowed or k in seen:raise ValueError('Invalid node')
        seen.add(k); x,y=map(float,n[-2:]); label=str(n[3])
        if not (40<=x<=4000 and 40<=y<=2000) or len(label)>100:raise ValueError('Invalid position or label')
        result.append([*allowed[k][:3],label,x,y])
    if seen!=set(allowed):raise ValueError('Missing node')
    links=[]
    for a,b in edges:
        if a not in seen or b not in seen or a==b or [a,b] in links or [b,a] in links:raise ValueError('Invalid connection')
        links.append([a,b])
    return result,links

def fresh_value(asset,code,now,stale):
    for p in asset.get('points',[]):
        if p['code']==code and p['quality']=='Good' and p['observed'] is not None and 0<=now-p['observed']<=stale:
            try:
                v=float(p['value']);return v if math.isfinite(v) else None
            except (ValueError,TypeError):return None

def metrics(asset,now,stale):
    p,q,i,v,r=[fresh_value(asset,k,now,stale) for k in ('active_mw','reactive_mvar','line_a','line_kv','rating_mva')]
    apparent=math.hypot(p,q) if p is not None and q is not None else None
    return {'MW':p,'MVAr':q,'A':i,'kV':v,'MVA':apparent,'Loading %':100*apparent/r if apparent is not None and r and r>0 else None,'Voltage THD %':fresh_value(asset,'thd_v',now,stale),'Current THD %':fresh_value(asset,'thd_i',now,stale)}


def balance(inputs,outputs,now,stale):
    a=[fresh_value(x,'active_mw',now,stale) for x in inputs]; b=[fresh_value(x,'active_mw',now,stale) for x in outputs]
    if not a or not b or any(x is None for x in a+b):return None
    return sum(a)-sum(b)
