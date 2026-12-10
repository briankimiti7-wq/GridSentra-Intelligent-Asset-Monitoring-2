import pytest
from gridsentra.twin import layout
from gridsentra.live_twin import validate_layout,metrics
from gridsentra.protocols import mqtt_event

def test_layout_validation():
    n,e=layout(True); assert {'dg','ats','dc'} <= {x[0] for x in n}; assert validate_layout(n,e,n)
    with pytest.raises(ValueError):validate_layout(n,e+[('bad','ats')],n)
    assert len(layout(False)[0])==10

def test_metrics():
    a={'points':[dict(code=k,value=v,quality='Good',observed=100) for k,v in [('active_mw',3),('reactive_mvar',4),('rating_mva',10)]]}
    assert metrics(a,110,90)['Loading %']==50
    assert metrics(a,200,90)['MW'] is None

def test_mqtt():
    assert mqtt_event(b'{"value":4,"quality":"Good","observed":123}', 'asset.point')['observed']==123
