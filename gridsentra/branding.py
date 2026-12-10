"""Display identities; persistent organisation and asset keys remain unchanged."""
from pathlib import Path
FULL_NAMES={'KENGEN':'Kenya Electricity Generating Company PLC','KETRACO':'Kenya Electricity Transmission Company Limited','KPLC':'The Kenya Power and Lighting Company PLC','INDUSTRIAL':'GridSentra Industrial Energy Solutions'}
SHORT_NAMES={'KENGEN':'KenGen','KETRACO':'KETRACO','KPLC':'KPLC','INDUSTRIAL':'GIES'}
def site_label(name):
    return name.removesuffix(' (Demo)').removesuffix(' — Demo')
def report_logo(data,org):
    if org not in FULL_NAMES and not org.isalnum(): return None
    p=Path(data)/'organisation_logos'/(org+'.png')
    return p if p.is_file() else None
