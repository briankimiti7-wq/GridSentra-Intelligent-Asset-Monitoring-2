import json,re,os
from .db import sites,put_state
from .service import log
from .branding import FULL_NAMES
DEFAULTS=FULL_NAMES.copy()
def organisations(config):
    p=config.data/'organisations.json'
    return {**(json.loads(p.read_text()) if p.exists() else {}),**DEFAULTS}
def register(config,actor,code,name):
    if actor['role']!='superadmin':raise PermissionError('Super administrator required')
    code=code.strip().upper();name=name.strip()
    if not re.fullmatch('[A-Z][A-Z0-9]{1,19}',code) or not name or len(name)>100:raise ValueError('Invalid organisation code or name')
    config.data.mkdir(parents=True,exist_ok=True);p=config.data/'organisations.json'
    if code in organisations(config):raise ValueError('Organisation already exists')
    data=json.loads(p.read_text()) if p.exists() else {};data[code]=name
    tmp=p.with_suffix('.tmp');tmp.write_text(json.dumps(data));os.replace(tmp,p)
def add_site(store,actor,code,name):
    if actor['role'] not in ('admin','superadmin') or store.org not in actor['organisations']:raise PermissionError('Organisation administrator required')
    code=code.strip().upper();name=name.strip()
    if not re.fullmatch('[A-Z0-9-]{1,30}',code) or not name or len(name)>100:raise ValueError('Invalid site code or name')
    if store.rows(sites,sites.c.id==code):raise ValueError('Site already exists')
    with store.tx() as c:c.execute(sites.insert().values(id=code,name=name));log(c,actor['name'],'Register site',code,name)
