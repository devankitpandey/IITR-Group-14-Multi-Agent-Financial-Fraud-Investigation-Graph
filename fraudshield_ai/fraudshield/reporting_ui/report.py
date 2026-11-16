"""Owner: Aaryan — PDF report export."""
from io import BytesIO
from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer
from reportlab.lib.styles import getSampleStyleSheet
from xml.sax.saxutils import escape

def pdf_bytes(case):
    out=BytesIO();doc=SimpleDocTemplate(out)
    styles=getSampleStyleSheet();story=[Paragraph('FraudShield AI — Investigation Case',styles['Title']),Spacer(1,12)]
    for key,value in case.report.items():
        story.append(Paragraph(f'<b>{escape(str(key))}:</b> {escape(str(value))}',styles['BodyText']));story.append(Spacer(1,8))
    story.append(Paragraph('ACADEMIC PROTOTYPE — HUMAN REVIEW REQUIRED',styles['Heading3']))
    doc.build(story)
    return out.getvalue()
