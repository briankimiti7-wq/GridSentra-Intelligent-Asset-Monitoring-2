from gridsentra.branding import FULL_NAMES,SHORT_NAMES,site_label,report_logo
from gridsentra.registry import organisations
from gridsentra.reports import pdf,word,xlsx
from types import SimpleNamespace
from PIL import Image
from io import BytesIO
from openpyxl import load_workbook
from docx import Document

def test_names(tmp_path):
    (tmp_path/'organisations.json').write_text('{"INDUSTRIAL":"Old Demo","CUSTOM":"Custom Ltd"}')
    names=organisations(SimpleNamespace(data=tmp_path))
    assert names['INDUSTRIAL']=='GridSentra Industrial Energy Solutions'
    assert names['CUSTOM']=='Custom Ltd'
    assert SHORT_NAMES['INDUSTRIAL']=='GIES'
    assert site_label('Plant (Demo)')=='Plant'

def test_branded_reports(tmp_path):
    folder=tmp_path/'organisation_logos';folder.mkdir();Image.new('RGB',(100,50)).save(folder/'INDUSTRIAL.png')
    logo=report_logo(tmp_path,'INDUSTRIAL'); snap={'assets':[],'kpis':[0,0,0]}; args=(snap,'Plant','Simulated data',FULL_NAMES['INDUSTRIAL'],logo)
    assert pdf(*args).startswith(b'%PDF')
    assert len(Document(BytesIO(word(*args))).inline_shapes)==1
    w=load_workbook(BytesIO(xlsx(*args)));assert w.active['G1'].value==FULL_NAMES['INDUSTRIAL'];assert len(w.active._images)==1
