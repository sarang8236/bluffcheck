"""Printable evidence report; all figures originate in the selected report."""
from html import escape
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.graphics.shapes import Drawing, Rect, String
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, LongTable
from .labs import intelligence


def write_pdf(report,path):
    styles=getSampleStyleSheet(); ink=colors.HexColor('#14263b'); teal=colors.HexColor('#087b70')
    styles.add(ParagraphStyle(name='Evidence',fontName='Helvetica',fontSize=8.5,leading=12,textColor=ink,splitLongWords=1))
    styles['Title'].textColor=ink; styles['Heading2'].textColor=teal
    def p(x,style='Evidence'): return Paragraph(escape(str(x if x is not None else 'Unavailable')).replace('\n','<br/>'),styles[style])
    def table(rows,widths):
        t=LongTable(rows,colWidths=widths,repeatRows=1,hAlign='LEFT');t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#d9f2ed')),('VALIGN',(0,0),(-1,-1),'TOP'),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,colors.HexColor('#f0f5f8')]),('TOPPADDING',(0,0),(-1,-1),7),('BOTTOMPADDING',(0,0),(-1,-1),7),('LINEBELOW',(0,0),(-1,0),.6,teal)]));return t
    def footer(c,doc):
        c.setFont('Helvetica',8);c.setFillColor(ink);c.drawString(42,28,'BLUFFCHECK / LOCAL TEST INTELLIGENCE');c.drawRightString(A4[0]-42,28,f'{doc.page}')
    story=[p('BLUFFCHECK  /  ENGINEERING INTELLIGENCE'),p('Mutation analysis report','Title'),p(report.get('project')),Spacer(1,12)]
    score=report.get('score'); cov=report.get('coverage'); counts=report.get('counts',{})
    story.extend([table([[p('Mutation score'),p('Code coverage'),p('Duration'),p('Run status')],[p(f'{score}%' if score is not None else None),p(f'{cov}%' if cov is not None else None),p(f"{report.get('duration','—')} s"),p(report.get('status'))]],[128,128,128,127]),Spacer(1,12),p('Evidence and scope','Heading2'),p(f"Eligible: {report.get('eligible',0)} | Omitted: {report.get('omitted',0)} | Engine: {report.get('engine_version','legacy')}"),p(f"Scoring policy: {report.get('scoring_policy','legacy')}. Killed / (killed + survived + not covered). Unresolved results are excluded; partial analyses are not proof of correctness."),p(f"Configuration: {report.get('configuration',{})}"),Spacer(1,8)])
    if sum(counts.values()):
        chart=Drawing(511,39); x=0; total=sum(counts.values()); palette={'killed':'#087b70','survived':'#c27b17','not_covered':'#8895a4','timed_out':'#7966b7','invalid':'#b84f56','execution_error':'#b84f56','cancelled':'#596579'}
        for key,n in sorted(counts.items()):
            w=511*n/total; chart.add(Rect(x,7,w,17,fillColor=colors.HexColor(palette.get(key,'#596579')),strokeColor=None));x+=w
        chart.add(String(0,30,'Distribution of all recorded mutation outcomes',fontSize=8,fillColor=ink));story.append(chart)
    story.append(table([[p('Outcome'),p('Count')]]+[[p(k.replace('_',' ')),p(v)] for k,v in sorted(counts.items())],[360,151]))
    for w in report.get('warnings',[]): story.append(p('Warning: '+str(w)))
    data=intelligence(report); story.append(p('Operator effectiveness','Heading2'))
    story.append(table([[p('Operator'),p('Score'),p('Eligible'),p('Unresolved')]]+[[p(r['operator']),p(r['score']),p(r['eligible']),p(r['unresolved'])] for r in data['operators']],[200,100,100,111]))
    story.extend([p('Review recommendations','Heading2'),p('Heuristic guidance only. Verify the expected behavior and run the proposed tests yourself.')])
    for r in data['recommendations']:
        story.extend([Spacer(1,8),p(f"{r['file']}:{r['line']} / {r['status']} / {r['operator']}"),p('Original: '+r['original']),p('Mutation: '+r['replacement']),p(r['advice'])])
    if not data['recommendations']: story.append(p('No surviving or uncovered mutations in the selected results.'))
    story.append(p('Full mutation evidence','Heading2'))
    for r in report.get('results',[]):
        story.extend([Spacer(1,5),p(f"{r['file']}:{r['line']} | {r['operator']} | {r['status']}"),p('Original: '+r['original']),p('Mutation: '+r['replacement'])])
    SimpleDocTemplate(str(path),pagesize=A4,rightMargin=42,leftMargin=42,topMargin=42,bottomMargin=48,title='BluffCheck mutation report').build(story,onFirstPage=footer,onLaterPages=footer)
