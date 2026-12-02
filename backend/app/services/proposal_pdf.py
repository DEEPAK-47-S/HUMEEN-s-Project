"""Genuine ReportLab Proposal & Quotation PDF generator."""

from io import BytesIO
from decimal import Decimal
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.pdfgen import canvas


def generate_proposal_pdf(
    *,
    company_name: str,
    proposal_id: str,
    customer_name: str,
    service_name: str,
    package_name: str,
    quotation_amount: Decimal,
    discount: Decimal,
    tax: Decimal,
    final_amount: Decimal,
    status: str,
    valid_until: str,
) -> bytes:
    buf = BytesIO()
    w, h = A4
    c = canvas.Canvas(buf, pagesize=A4)

    c.setFillColor(colors.HexColor("#0018E6"))
    c.rect(40, h - 80, 36, 36, fill=1, stroke=0)
    c.setFillColor(colors.white)
    c.setFont("Helvetica-Bold", 18)
    c.drawCentredString(58, h - 68, "H")

    c.setFillColor(colors.HexColor("#0F172A"))
    c.setFont("Helvetica-Bold", 16)
    c.drawString(88, h - 58, company_name)
    c.setFont("Helvetica", 10)
    c.setFillColor(colors.HexColor("#64748B"))
    c.drawString(88, h - 74, "OFFICIAL PROPOSAL & QUOTATION")

    c.setStrokeColor(colors.HexColor("#CBD5E1"))
    c.line(40, h - 96, w - 40, h - 96)

    y = h - 130
    c.setFillColor(colors.HexColor("#0F172A"))
    c.setFont("Helvetica-Bold", 11)
    c.drawString(40, y, f"Proposal ID: {proposal_id[:8].upper()}")
    c.drawRightString(w - 40, y, f"Status: {status}")
    y -= 22
    c.setFont("Helvetica", 10)
    c.drawString(40, y, f"Prepared For: {customer_name}")
    c.drawRightString(w - 40, y, f"Valid Until: {valid_until or '30 Days'}")

    y -= 36
    c.setFillColor(colors.HexColor("#F8FAFC"))
    c.rect(40, y - 10, w - 80, 26, fill=1, stroke=1)
    c.setFillColor(colors.HexColor("#0F172A"))
    c.setFont("Helvetica-Bold", 10)
    c.drawString(50, y, "Service / Package")
    c.drawRightString(w - 50, y, "Amount (INR)")

    y -= 28
    c.setFont("Helvetica", 10)
    c.drawString(50, y, f"{service_name} ({package_name or 'Standard'})")
    c.drawRightString(w - 50, y, f"Rs. {quotation_amount:,.2f}")

    y -= 22
    c.drawString(50, y, "Discount")
    c.drawRightString(w - 50, y, f"- Rs. {discount:,.2f}")

    y -= 22
    c.drawString(50, y, "Tax (GST)")
    c.drawRightString(w - 50, y, f"+ Rs. {tax:,.2f}")

    y -= 30
    c.setFillColor(colors.HexColor("#ECFDF5"))
    c.rect(40, y - 8, w - 80, 28, fill=1, stroke=1)
    c.setFillColor(colors.HexColor("#0F172A"))
    c.setFont("Helvetica-Bold", 11)
    c.drawString(50, y, "TOTAL QUOTATION VALUE")
    c.drawRightString(w - 50, y, f"Rs. {final_amount:,.2f}")

    c.setFillColor(colors.HexColor("#64748B"))
    c.setFont("Helvetica", 8.5)
    c.drawCentredString(w / 2, 40, "-- This is a system-generated proposal from HUMEEN OS. --")
    c.showPage()
    c.save()
    return buf.getvalue()
