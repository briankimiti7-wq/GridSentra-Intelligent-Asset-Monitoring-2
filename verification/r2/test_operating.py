from gridsentra.operating import readings
import math

def asset(c='transformer',quality='Fresh'):
 return dict(category=c,name=c,id='INDUSTRIAL-HYBRID-'+c.upper()+'-001',passport='{}',quality=quality,condition='Normal',points=[])
def test_transformer():
 m,_=readings(asset(),100,90,'demo');assert math.isclose(m['MVA'],math.hypot(m['MW'],m['MVAr']));assert math.isclose(m['A']*3,m['Secondary current (A)']);assert m['kV']==33
 defunct=readings(asset(quality='Stale'),100,90,'demo')[0];assert defunct['MW'] is None
 assert readings(asset(),100,90,'jsonl')[0]['MW'] is None

def test_diesel():
 m,_=readings(asset('diesel'),100,90,'demo');assert m['MW']==m['A']==0
