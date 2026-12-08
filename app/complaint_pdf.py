import os
from io import BytesIO
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont, TTFError
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer


def complaint_pdf(draft):
    output = BytesIO()
    document = SimpleDocTemplate(output, pagesize=A4, title="Cybercrime complaint draft",
                                 author="CyberRevive AI")
    font = "Helvetica"
    configured_font = os.getenv("COMPLAINT_FONT_PATH", "").strip()
    if configured_font:
        font_path = Path(configured_font)
        if font_path.suffix.lower() != ".ttf":
            raise ValueError("COMPLAINT_FONT_PATH must point to a readable .ttf file.")
        try:
            pdfmetrics.registerFont(TTFont("ComplaintText", str(font_path)))
        except (OSError, TTFError):
            raise ValueError("The configured complaint PDF font could not be loaded.") from None
        font = "ComplaintText"
    body = ParagraphStyle("Draft", fontName=font, fontSize=10.5, leading=16, textColor=HexColor("#17243b"))
    title = ParagraphStyle("Heading", parent=body, fontName="Helvetica-Bold", fontSize=18, leading=23)
    story = [Paragraph("Cybercrime complaint draft", title), Spacer(1, 12)]
    for paragraph in draft.split("\n\n"):
        if paragraph.strip():
            story.append(Paragraph(escape(paragraph).replace("\n", "<br/>"), body))
            story.append(Spacer(1, 8))
    story.extend([
        Spacer(1, 14),
        Paragraph("National Cyber Crime Reporting Portal: https://cybercrime.gov.in/", body),
        Paragraph("For cyber financial fraud in India, call 1930.", body),
    ])
    document.build(story)
    output.seek(0)
    return output
