from io import BytesIO
from datetime import datetime,timezone
from xml.sax.saxutils import escape
from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,Table,TableStyle
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4,landscape
from openpyxl import Workbook

def rows(snapshot):
    return [dict(Equipment=a['name'],Asset_ID=a['id'],Category=a['category'],Condition=a['condition'],Data_quality=a['quality'],Sample_age_s=a['age']) for a in snapshot['assets']]
def xlsx(snapshot,site,source,organisation="",logo=None):
    b=BytesIO();w=Workbook();s=w.active;s.title='Equipment condition';s.append(['GRIDSENTRA',site,source,datetime.now(timezone.utc).isoformat()]);rr=rows(snapshot)
    s['G1']=organisation
    if logo:
        from openpyxl.drawing.image import Image
        im=Image(str(logo));im.width=100;im.height=50;s.add_image(im,'H1')
    if rr:s.append(list(rr[0]));[s.append([("'"+v if isinstance(v,str) and v.startswith(('=','+','-','@')) else v) for v in r.values()]) for r in rr]
    s.freeze_panes='A3'
    for col,width in zip('ABCDEF',[28,47,20,18,18,20]):s.column_dimensions[col].width=width
    w.save(b);return b.getvalue()
def pdf(snapshot,site,source,organisation="",logo=None):
    b=BytesIO();styles=getSampleStyleSheet();doc=SimpleDocTemplate(b,pagesize=landscape(A4),leftMargin=25,rightMargin=25);story=[Paragraph('GridSentra | Substation condition report',styles['Title']),Paragraph(escape(site+' · '+source+' · '+datetime.now(timezone.utc).isoformat()),styles['Normal']),Spacer(1,14)]
    if organisation:story.insert(1,Paragraph(escape(organisation),styles['Heading2']))
    if logo:
        from reportlab.platypus import Image
        story.insert(0,Image(str(logo),width=90,height=45))
    rr=rows(snapshot);data=[['Equipment','Asset ID','Condition','Data quality','Age (s)']]+[[r['Equipment'],r['Asset_ID'],r['Condition'],r['Data_quality'],str(r['Sample_age_s'] or '—')] for r in rr]
    table=Table(data,repeatRows=1,colWidths=[145,285,90,90,70]);table.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#183960')),('TEXTCOLOR',(0,0),(-1,0),colors.white),('FONTSIZE',(0,0),(-1,-1),8),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.HexColor('#eef3f8'),colors.white]),('BOTTOMPADDING',(0,0),(-1,-1),6)]));story.append(table);doc.build(story);return b.getvalue()

def word(snapshot,site,source,organisation="",logo=None):
    from docx import Document
    d=Document()
    if logo:
        from docx.shared import Inches
        d.add_picture(str(logo),width=Inches(1.2))
    if organisation:d.add_paragraph(organisation)
    d.add_heading('GridSentra | Engineering condition assessment',0);d.add_paragraph(f'{site} | {source} | {datetime.now(timezone.utc).isoformat()}');d.add_heading('Executive summary',1);d.add_paragraph(f"Assets: {snapshot['kpis'][0]}; critical alerts: {snapshot['kpis'][1]}; warnings: {snapshot['kpis'][2]}. Engineering review required.")
    d.add_heading('Equipment condition',1);t=d.add_table(rows=1,cols=4);t.style='Light Shading Accent 1'
    for c,v in zip(t.rows[0].cells,['Asset','Category','Condition','Data quality']):c.text=v
    for a in snapshot['assets']:
        for c,v in zip(t.add_row().cells,[a['id'],a['category'],a['condition'],a['quality']]):c.text=str(v)
    d.add_heading('Recommendations and approval',1);d.add_paragraph('Review active alerts and verify missing or stale data before making operational decisions.');d.add_paragraph('Prepared by: __________   Reviewed by: __________');b=BytesIO();d.save(b);return b.getvalue()
