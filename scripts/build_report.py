"""Generate the assignment summary PDF using ReportLab."""
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, KeepTogether,
)


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "reports" / "Drone_Security_Analyst_Report.pdf"


def build_report(destination: Path = OUTPUT) -> Path:
    destination.parent.mkdir(parents=True, exist_ok=True)
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(
        name="ReportTitle", parent=styles["Title"], alignment=TA_CENTER,
        textColor=colors.HexColor("#12304a"), spaceAfter=18,
    ))
    styles.add(ParagraphStyle(
        name="SmallBody", parent=styles["BodyText"], fontSize=9, leading=13,
    ))
    doc = SimpleDocTemplate(
        str(destination), pagesize=letter, rightMargin=0.7 * inch,
        leftMargin=0.7 * inch, topMargin=0.65 * inch, bottomMargin=0.65 * inch,
        title="Drone Security Analyst - Prototype Report",
        author="Drone Security Analyst prototype",
    )
    story = [
        Paragraph("Drone Security Analyst", styles["ReportTitle"]),
        Paragraph("Prototype Summary · Simulated Data Only", styles["Heading2"]),
        Paragraph(
            "This prototype demonstrates a local workflow for turning simulated drone telemetry "
            "and text-described frames into timestamped detections, searchable records, and "
            "explainable alerts. It is not connected to a live drone or real video feed.",
            styles["BodyText"],
        ),
        Spacer(1, 12),
        Paragraph("Feature and value", styles["Heading2"]),
        Paragraph(
            "The prototype helps property operators review illustrative patrol activity in one "
            "place. Its requirements are: (1) process validated simulated records; (2) index "
            "frames and detections in SQLite for object/location/time queries; and (3) surface "
            "rule-based loitering, repeat-truck, and after-hours restricted-zone alerts for "
            "human review.", styles["BodyText"],
        ),
        Spacer(1, 12),
        Paragraph("Architecture", styles["Heading2"]),
        Paragraph(
            "A seeded simulator generates FrameRecord objects. Validation is followed by a "
            "transparent text analyzer, SQLite persistence, and deterministic alert evaluation. "
            "A local analyst routes keyword queries to the index, while a Streamlit dashboard "
            "presents overview, search, and analyst pages. No network model or API key is used.",
            styles["BodyText"],
        ),
        Spacer(1, 12),
        Paragraph("Prototype behavior", styles["Heading2"]),
    ]
    rows = [
        ["Capability", "Demonstration"],
        ["Frame indexing", "12 deterministic records with timestamps and telemetry fields"],
        ["Text extraction", "People, trucks/vans/cars, color/model terms, and activity labels"],
        ["Loitering", "3 gate observations across at least 10 minutes, within a 20-minute gap"],
        ["Repeat vehicle", "2 or more truck observations on the same simulated day"],
        ["Restricted zone", "Person or vehicle in configured restricted zone, 22:00–04:59"],
        ["Search/export", "SQLite object and location query; CSV export"],
    ]
    table = Table(rows, colWidths=[1.45 * inch, 5.2 * inch], repeatRows=1)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#12304a")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#cbd5e1")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f1f5f9")]),
        ("FONTSIZE", (0, 0), (-1, -1), 8.5),
        ("LEFTPADDING", (0, 0), (-1, -1), 7),
        ("RIGHTPADDING", (0, 0), (-1, -1), 7),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    story.extend([table, Spacer(1, 12)])
    story.append(KeepTogether([
        Paragraph("Quality assurance", styles["Heading2"]),
        Paragraph(
            "The automated suite verifies deterministic simulation, input checks, extraction, "
            "all three alert types, indexed search, repeat-safe ingestion, analyst responses, "
            "bounded context, and JSON/CSV exports. Run <font name='Courier'>python -m pytest -q</font> "
            "from the project root for the exact current result.",
            styles["SmallBody"],
        ),
    ]))
    story.extend([
        Spacer(1, 12),
        Paragraph("AI-assisted development and limits", styles["Heading2"]),
        Paragraph(
            "AI assistance was used to scaffold the architecture, deterministic extraction/rules, "
            "tests, and documentation. These rules have not been validated for real security use. "
            "Optional image-captioning and LangChain adapters are included but use no hosted model "
            "by default. The prototype makes no identity claims, uses synthetic data, and requires "
            "human review; it is not evidence or a safety guarantee.",
            styles["SmallBody"],
        ),
    ])
    doc.build(story)
    return destination


if __name__ == "__main__":
    print(build_report())
