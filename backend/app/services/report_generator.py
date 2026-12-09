from datetime import timezone
from io import BytesIO
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Image, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from .image_validation import safe_original_filename


FOREST = colors.HexColor("#285638")
SAGE = colors.HexColor("#6F946E")
PALE = colors.HexColor("#EEF3EB")
INK = colors.HexColor("#27372C")
MUTED = colors.HexColor("#778279")


def _text(value) -> str:
    return escape(str(value or "")).replace("\n", "<br/>")


def _timestamp(value) -> str:
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")


def _draw_page(canvas, document):
    canvas.saveState()
    width, height = letter
    canvas.setFillColor(FOREST)
    canvas.roundRect(44, height - 61, 27, 27, 7, fill=1, stroke=0)
    canvas.setFillColor(colors.white)
    canvas.setFont("Helvetica-Bold", 13)
    canvas.drawCentredString(57.5, height - 52, "A")
    canvas.setFillColor(INK)
    canvas.setFont("Helvetica-Bold", 13)
    canvas.drawString(80, height - 48, "AgriScan AI")
    canvas.setFillColor(MUTED)
    canvas.setFont("Helvetica", 8)
    canvas.drawRightString(width - 44, height - 47, "PLANT HEALTH DIAGNOSIS REPORT")
    canvas.setStrokeColor(colors.HexColor("#E6EBE3"))
    canvas.line(44, height - 72, width - 44, height - 72)
    canvas.line(44, 39, width - 44, 39)
    canvas.setFillColor(MUTED)
    canvas.setFont("Helvetica", 8)
    canvas.drawString(44, 26, "Informational report · Model confidence is not clinical certainty")
    canvas.drawRightString(width - 44, 26, f"Page {document.page}")
    canvas.restoreState()


def create_diagnosis_pdf(diagnosis, top_predictions, disease_info, image_path) -> bytes:
    buffer = BytesIO()
    document = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        rightMargin=44,
        leftMargin=44,
        topMargin=91,
        bottomMargin=54,
        title=f"AgriScan AI diagnosis report {diagnosis.id}",
        author="AgriScan AI",
    )
    base = getSampleStyleSheet()
    styles = {
        "title": ParagraphStyle("AgriTitle", parent=base["Heading1"], fontName="Helvetica-Bold", fontSize=22, leading=27, textColor=INK, spaceAfter=4),
        "subtitle": ParagraphStyle("AgriSubtitle", parent=base["BodyText"], fontName="Helvetica", fontSize=9, leading=13, textColor=MUTED, spaceAfter=14),
        "section": ParagraphStyle("AgriSection", parent=base["Heading2"], fontName="Helvetica-Bold", fontSize=11, leading=14, textColor=FOREST, spaceBefore=13, spaceAfter=6),
        "body": ParagraphStyle("AgriBody", parent=base["BodyText"], fontName="Helvetica", fontSize=9, leading=13, textColor=INK, alignment=TA_LEFT),
        "small": ParagraphStyle("AgriSmall", parent=base["BodyText"], fontName="Helvetica", fontSize=8, leading=11, textColor=MUTED),
        "disclaimer": ParagraphStyle("AgriDisclaimer", parent=base["BodyText"], fontName="Helvetica", fontSize=8, leading=12, textColor=MUTED, backColor=PALE, borderPadding=8),
    }
    story = [
        Paragraph("Diagnosis report", styles["title"]),
        Paragraph(f"Diagnosis ID {diagnosis.id} · {_timestamp(diagnosis.created_at)}", styles["subtitle"]),
    ]

    if image_path is not None and image_path.is_file():
        photo = Image(str(image_path), width=3.5 * inch, height=2.3 * inch, kind="proportional", hAlign="LEFT")
        photo.hAlign = "LEFT"
        story.extend([photo, Spacer(1, 7)])
    else:
        story.extend([Paragraph("Uploaded leaf image is not available on this device.", styles["small"]), Spacer(1, 7)])

    disease_label = diagnosis.predicted_disease
    if diagnosis.health_status == "Inconclusive":
        disease_label = "Inconclusive — no confirmed class"
    values = [
        [Paragraph("Plant species", styles["small"]), Paragraph("Prediction", styles["small"])],
        [Paragraph(f"<b>{_text(diagnosis.plant_species)}</b>", styles["body"]), Paragraph(f"<b>{_text(disease_label)}</b>", styles["body"])],
        [Paragraph("Health status", styles["small"]), Paragraph("Model confidence", styles["small"])],
        [Paragraph(f"<b>{_text(diagnosis.health_status)}</b>", styles["body"]), Paragraph(f"<b>{diagnosis.confidence * 100:.1f}%</b>", styles["body"])],
        [Paragraph("Original image filename", styles["small"]), Paragraph("Model version", styles["small"])],
        [Paragraph(_text(safe_original_filename(diagnosis.original_filename)), styles["body"]), Paragraph(_text(diagnosis.model_version), styles["body"])],
    ]
    info = Table(values, colWidths=[3.35 * inch, 3.35 * inch], hAlign="LEFT")
    info.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), PALE),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 9),
        ("RIGHTPADDING", (0, 0), (-1, -1), 9),
        ("TOPPADDING", (0, 0), (-1, -1), 7),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("LINEBELOW", (0, 1), (-1, 1), 4, colors.white),
        ("LINEBELOW", (0, 3), (-1, 3), 4, colors.white),
        ("ROUNDEDCORNERS", [7, 7, 7, 7]),
    ]))
    story.append(info)

    story.append(Paragraph("Top predictions", styles["section"]))
    if top_predictions:
        rows = [["Class", "Probability"]]
        rows.extend([[prediction.get("class_name", "Unknown"), f"{float(prediction.get('probability', 0)) * 100:.1f}%"] for prediction in top_predictions[:3]])
        top = Table(rows, colWidths=[5.5 * inch, 1.2 * inch], hAlign="LEFT")
        top.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), FOREST),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 8),
            ("TEXTCOLOR", (0, 1), (-1, -1), INK),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, PALE]),
            ("ALIGN", (1, 0), (1, -1), "RIGHT"),
            ("LEFTPADDING", (0, 0), (-1, -1), 8),
            ("RIGHTPADDING", (0, 0), (-1, -1), 8),
            ("TOPPADDING", (0, 0), (-1, -1), 6),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ]))
        story.append(top)

    if disease_info:
        label_prefix = "Candidate guide (not a confirmed diagnosis)" if diagnosis.health_status == "Inconclusive" else "Disease guide"
        story.append(Paragraph(label_prefix, styles["section"]))
        story.append(Paragraph(f"<b>{_text(disease_info.disease_name)}</b> · {_text(disease_info.category)}", styles["body"]))
        story.append(Paragraph("Symptoms", styles["section"]))
        story.append(Paragraph(_text(disease_info.symptoms), styles["body"]))
        story.append(Paragraph("Prevention", styles["section"]))
        story.append(Paragraph(_text(disease_info.prevention), styles["body"]))
        story.append(Paragraph("Management", styles["section"]))
        story.append(Paragraph(_text(disease_info.management), styles["body"]))
    else:
        story.append(Paragraph("Disease guidance", styles["section"]))
        story.append(Paragraph("No curated guide matched this model class. Request a local agricultural assessment before acting on the result.", styles["body"]))

    story.append(Spacer(1, 14))
    story.append(Paragraph(
        "This report records a machine-learning prediction from one leaf image. Model confidence is not clinical certainty. "
        "Image conditions and similar-looking symptoms can affect results. Use this report as an informational aid and consult a qualified agricultural professional for confirmation and crop-specific decisions.",
        styles["disclaimer"],
    ))
    document.build(story, onFirstPage=_draw_page, onLaterPages=_draw_page)
    return buffer.getvalue()
