import numpy as np
import pytest
from gridsentra.intelligence import health,dga,thermal,forecast,anomalies
from gridsentra.config import Config
from gridsentra.registry import register,organisations,add_site
from gridsentra.db import Store,sites
from gridsentra.service import seed,add_asset

def test_dga():
    r=dga(dict(h2=10,co=20,ch4=30,c2h6=10,c2h4=40,c2h2=30));assert r['TDCG ppm']==140;assert sum(r['Duval coordinates %'].values())==100

def test_thermal():assert thermal(110,25,2)['Equivalent ageing hours']==pytest.approx(2)

def test_forecast():assert forecast(np.arange(30),horizon=2)==pytest.approx([30,31])

def test_missing():assert health({'points':[],'condition':'Normal'},[],0,90)['score'] is None

def test_registry(tmp_path):
    cfg=Config(tmp_path,source='jsonl');actor={'role':'superadmin','name':'Admin','organisations':['TEST']};register(cfg,actor,'TEST','Test utility');assert organisations(cfg)['TEST']=='Test utility';store=Store(cfg,'TEST');seed(store);add_site(store,actor,'S1','Site 1');assert store.rows(sites)[0]['id']=='S1';assert add_asset(store,actor,'S1','generator',1,'Generator 1')=='TEST-S1-GENERATOR-001'
    with pytest.raises(PermissionError):register(cfg,{'role':'viewer'},'BAD','Bad')
