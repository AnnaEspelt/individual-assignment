import streamlit as st
import pandas as pd
from datetime import datetime
import io
import base64

# PDF generation
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image, Table, TableStyle, HRFlowable
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.units import cm

# GPS location
try:
    from streamlit_gps_location import gps_location_button
    GPS_AVAILABLE = True
except ImportError:
    GPS_AVAILABLE = False

# ── Page config ──────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Field Report",
    page_icon="🔬",
    layout="centered",
)

# ── Custom CSS ────────────────────────────────────────────────────────────────
st.markdown("""
<style>
    .main { padding: 1rem; }
    .section-header {
        background: #1a5276;
        color: white;
        padding: 0.5rem 1rem;
        border-radius: 6px;
        font-weight: bold;
        margin-bottom: 0.5rem;
    }
    .stButton > button {
        width: 100%;
        border-radius: 8px;
        font-weight: bold;
    }
</style>
""", unsafe_allow_html=True)

# ── Header ────────────────────────────────────────────────────────────────────
st.markdown("## 🔬 Field Discovery Reporter")
st.caption("Document and report a discovery in a structured and professional way.")
st.divider()

# ══════════════════════════════════════════════════════════════════════════════
# SECTION 1 — User Information
# ══════════════════════════════════════════════════════════════════════════════
st.markdown('<div class="section-header">1 · Researcher Information</div>', unsafe_allow_html=True)

researcher_name = st.text_input("👤 Researcher name *", placeholder="e.g. Ana García")
discovery_title = st.text_input("📌 Title of the discovery *", placeholder="e.g. Rare orchid specimen — Montserrat hillside")
description = st.text_area(
    "📝 Observations / Notes *",
    placeholder="Describe what you observed, context, conditions…",
    height=130,
)
report_date = st.date_input("📅 Report date", value=datetime.today())

st.divider()

# ══════════════════════════════════════════════════════════════════════════════
# SECTION 2 — GPS Location
# ══════════════════════════════════════════════════════════════════════════════
st.markdown('<div class="section-header">2 · GPS Location</div>', unsafe_allow_html=True)

location_data = None

if GPS_AVAILABLE:
    location_data = gps_location_button(buttonText="📍 Capture my GPS location")
else:
    st.info("GPS widget not installed — enter coordinates manually below.")

# Always allow manual entry as fallback / override
with st.expander("✏️ Enter / override coordinates manually"):
    col1, col2 = st.columns(2)
    with col1:
        manual_lat = st.number_input("Latitude", value=41.3851, format="%.6f")
    with col2:
        manual_lon = st.number_input("Longitude", value=2.1734, format="%.6f")
    use_manual = st.checkbox("Use these coordinates", value=not GPS_AVAILABLE)

# Resolve final coordinates
if use_manual:
    lat = manual_lat
    lon = manual_lon
    coords_source = "manual"
elif location_data and location_data.get("latitude") is not None:
    lat = location_data["latitude"]
    lon = location_data["longitude"]
    coords_source = "gps"
else:
    lat = None
    lon = None
    coords_source = None

if lat is not None and lon is not None:
    st.success(f"📍 Coordinates: **{lat:.6f}°N, {lon:.6f}°E** ({coords_source})")
    map_df = pd.DataFrame({"lat": [lat], "lon": [lon]})
    st.map(map_df, zoom=13)
else:
    st.warning("No location captured yet.")

st.divider()

# ══════════════════════════════════════════════════════════════════════════════
# SECTION 3 — Visual Evidence
# ══════════════════════════════════════════════════════════════════════════════
st.markdown('<div class="section-header">3 · Visual Evidence</div>', unsafe_allow_html=True)

photo = st.camera_input("📸 Take a photo of your discovery")

if photo is None:
    photo = st.file_uploader("Or upload an existing photo", type=["jpg", "jpeg", "png"])

if photo:
    st.image(photo, caption="Evidence photo", use_container_width=True)

st.divider()

# ══════════════════════════════════════════════════════════════════════════════
# SECTION 4 — PDF Report Generation
# ══════════════════════════════════════════════════════════════════════════════
st.markdown('<div class="section-header">4 · Generate PDF Report</div>', unsafe_allow_html=True)


def build_pdf(researcher, title, notes, date_str, latitude, longitude, photo_bytes):
    """Build and return PDF bytes using ReportLab."""
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=2 * cm,
        rightMargin=2 * cm,
        topMargin=2 * cm,
        bottomMargin=2 * cm,
    )

    styles = getSampleStyleSheet()
    green = colors.HexColor("#1e8449")
    dark  = colors.HexColor("#1a252f")

    title_style = ParagraphStyle(
        "ReportTitle",
        parent=styles["Title"],
        fontSize=20,
        textColor=colors.white,
        spaceAfter=6,
        alignment=1,
    )
    heading_style = ParagraphStyle(
        "SectionHead",
        parent=styles["Heading2"],
        fontSize=12,
        textColor=dark,
        spaceBefore=12,
        spaceAfter=4,
    )
    body_style = ParagraphStyle(
        "Body",
        parent=styles["Normal"],
        fontSize=10,
        leading=14,
        textColor=dark,
    )
    label_style = ParagraphStyle(
        "Label",
        parent=styles["Normal"],
        fontSize=9,
        textColor=colors.grey,
    )

    story = []

    # ── Title banner ──────────────────────────────────────────────────────────
    title_table = Table(
        [[Paragraph("FIELD REPORT", title_style)]],
        colWidths=[17 * cm],
    )
    title_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), green),
        ("TOPPADDING",    (0, 0), (-1, -1), 14),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 14),
        ("LEFTPADDING",   (0, 0), (-1, -1), 10),
        ("RIGHTPADDING",  (0, 0), (-1, -1), 10),
        ("ROUNDEDCORNERS", [6]),
    ]))
    story.append(title_table)
    story.append(Spacer(1, 0.5 * cm))

    # ── Meta info table ───────────────────────────────────────────────────────
    coords_str = (
        f"Lat {latitude:.5f}, Lon {longitude:.5f}"
        if latitude is not None else "Not recorded"
    )
    meta_data = [
        [Paragraph(f"<b>Researcher:</b> {researcher}", body_style),
         Paragraph(f"<b>Date:</b> {date_str}", body_style)],
        [Paragraph(f"Coordinates: {coords_str}", label_style), ""],
    ]
    meta_table = Table(meta_data, colWidths=[10 * cm, 7 * cm])
    meta_table.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    story.append(meta_table)
    story.append(HRFlowable(width="100%", thickness=1, color=colors.lightgrey, spaceAfter=8))

    # ── Discovery details ─────────────────────────────────────────────────────
    story.append(Paragraph(f"<b>Finding:</b> {title}", heading_style))
    story.append(Paragraph("<b>Observations:</b>", label_style))
    story.append(Spacer(1, 0.2 * cm))
    story.append(Paragraph(notes.replace("\n", "<br/>"), body_style))
    story.append(Spacer(1, 0.5 * cm))

    # ── Photo ─────────────────────────────────────────────────────────────────
    if photo_bytes:
        story.append(Paragraph("<b>Visual Evidence</b>", heading_style))
        story.append(HRFlowable(width="100%", thickness=0.5, color=colors.lightgrey, spaceAfter=6))
        img_io = io.BytesIO(photo_bytes)
        img = Image(img_io, width=10 * cm, height=8 * cm, kind="proportional")
        story.append(img)

    # ── Footer note ───────────────────────────────────────────────────────────
    story.append(Spacer(1, 1 * cm))
    story.append(HRFlowable(width="100%", thickness=0.5, color=colors.lightgrey))
    story.append(Spacer(1, 0.2 * cm))
    story.append(Paragraph(
        f"Report generated on {datetime.now().strftime('%Y-%m-%d %H:%M')} · Field Discovery Reporter",
        ParagraphStyle("Footer", parent=styles["Normal"], fontSize=7, textColor=colors.grey, alignment=1),
    ))

    doc.build(story)
    buffer.seek(0)
    return buffer.read()


generate_btn = st.button("📄 Generate & Download PDF Report", type="primary")

if generate_btn:
    # Validation
    errors = []
    if not researcher_name.strip():
        errors.append("Researcher name is required.")
    if not discovery_title.strip():
        errors.append("Discovery title is required.")
    if not description.strip():
        errors.append("Observations / notes are required.")
    if lat is None or lon is None:
        errors.append("GPS location is required (capture or enter manually).")

    if errors:
        for e in errors:
            st.error(f"⚠️ {e}")
    else:
        with st.spinner("Generating your field report PDF…"):
            photo_bytes = photo.read() if photo else None

            try:
                pdf_bytes = build_pdf(
                    researcher=researcher_name.strip(),
                    title=discovery_title.strip(),
                    notes=description.strip(),
                    date_str=report_date.strftime("%d/%m/%Y"),
                    latitude=lat,
                    longitude=lon,
                    photo_bytes=photo_bytes,
                )
                st.success("✅ Report generated successfully!")
                st.download_button(
                    label="⬇️ Download PDF Report",
                    data=pdf_bytes,
                    file_name=f"field_report_{report_date.strftime('%Y%m%d')}.pdf",
                    mime="application/pdf",
                    use_container_width=True,
                )
            except Exception as ex:
                st.error(f"❌ Error generating PDF: {ex}")
