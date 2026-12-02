"""Genuine PDF Payslip generator matching the HUMEEN OS reference layout."""

from io import BytesIO
from decimal import Decimal, ROUND_HALF_UP
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib import colors
from reportlab.pdfgen import canvas


def _indian_number_to_words(n: int) -> str:
    """Convert non-negative integer to Indian English words (Thousand, Lakh, Crore)."""
    if n == 0:
        return "Zero"
    ones = [
        "", "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine",
        "Ten", "Eleven", "Twelve", "Thirteen", "Fourteen", "Fifteen", "Sixteen",
        "Seventeen", "Eighteen", "Nineteen",
    ]
    tens = ["", "", "Twenty", "Thirty", "Forty", "Fifty", "Sixty", "Seventy", "Eighty", "Ninety"]

    def _two_digits(num: int) -> str:
        if num < 20:
            return ones[num]
        return (tens[num // 10] + (" " + ones[num % 10] if num % 10 else "")).strip()

    def _three_digits(num: int) -> str:
        if num >= 100:
            rem = num % 100
            return ones[num // 100] + " Hundred" + (" " + _two_digits(rem) if rem else "")
        return _two_digits(num)

    parts = []
    crore = n // 10_000_000
    n %= 10_000_000
    lakh = n // 100_000
    n %= 100_000
    thousand = n // 1_000
    n %= 1_000

    if crore:
        parts.append(f"{_three_digits(crore)} Crore")
    if lakh:
        parts.append(f"{_two_digits(lakh)} Lakh")
    if thousand:
        parts.append(f"{_two_digits(thousand)} Thousand")
    if n:
        parts.append(_three_digits(n))
    return " ".join(parts).strip()


def amount_in_indian_words(amount: Decimal) -> str:
    """Format Decimal amount as 'Indian Rupee ... Only'."""
    quantized = amount.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    if quantized < 0:
        return f"Minus {amount_in_indian_words(abs(quantized))}"
    rupees = int(quantized)
    paise = int((quantized - rupees) * 100)
    words = _indian_number_to_words(rupees)
    if paise > 0:
        paise_words = _indian_number_to_words(paise)
        return f"Indian Rupee {words} and {paise_words} Paise Only"
    return f"Indian Rupee {words} Only"


def format_inr(amount: Decimal) -> str:
    """Format Decimal with Indian comma grouping and 2 decimal places."""
    quantized = amount.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    sign = "-" if quantized < 0 else ""
    val = abs(quantized)
    whole, frac = f"{val:.2f}".split(".")
    if len(whole) > 3:
        last3 = whole[-3:]
        rest = whole[:-3]
        groups = []
        while len(rest) > 2:
            groups.insert(0, rest[-2:])
            rest = rest[:-2]
        if rest:
            groups.insert(0, rest)
        whole_fmt = ",".join(groups) + "," + last3
    else:
        whole_fmt = whole
    return f"{sign}Rs. {whole_fmt}.{frac}"


def generate_payslip_pdf(
    *,
    company_name: str,
    company_address: str,
    employee_name: str,
    employee_id: str,
    pay_period: str,
    pay_date: str,
    paid_days: int,
    lop_days: int,
    earnings: list[tuple[str, Decimal]],
    deductions: list[tuple[str, Decimal]],
) -> bytes:
    """Generate a genuine A4-landscape PDF payslip matching the HUMEEN reference."""
    buf = BytesIO()
    page_w, page_h = landscape(A4)
    c = canvas.Canvas(buf, pagesize=(page_w, page_h))

    margin = 36
    # Outer thin boundary
    c.setStrokeColor(colors.HexColor("#E2E8F0"))
    c.setLineWidth(1)
    c.roundRect(margin - 12, margin - 12, page_w - 2 * (margin - 12), page_h - 2 * (margin - 12), 6)

    # Header: Blue square logo + Company Name & Address (Left)
    logo_size = 44
    logo_x = margin + 6
    logo_y = page_h - margin - logo_size
    c.setFillColor(colors.HexColor("#0018E6"))
    c.roundRect(logo_x, logo_y, logo_size, logo_size, 4, fill=1, stroke=0)
    c.setFillColor(colors.white)
    c.setFont("Helvetica-Bold", 20)
    c.drawCentredString(logo_x + logo_size / 2, logo_y + 14, "H")

    c.setFillColor(colors.HexColor("#0F172A"))
    c.setFont("Helvetica-Bold", 16)
    c.drawString(logo_x + logo_size + 14, logo_y + 24, company_name)
    c.setFillColor(colors.HexColor("#64748B"))
    c.setFont("Helvetica", 9.5)
    c.drawString(logo_x + logo_size + 14, logo_y + 8, company_address)

    # Header Right: Payslip For the Month + Month Year
    c.setFillColor(colors.HexColor("#64748B"))
    c.setFont("Helvetica", 10)
    c.drawRightString(page_w - margin - 6, logo_y + 26, "Payslip For the Month")
    c.setFillColor(colors.HexColor("#0F172A"))
    c.setFont("Helvetica-Bold", 14)
    c.drawRightString(page_w - margin - 6, logo_y + 8, pay_period)

    # Horizontal divider
    div_y = logo_y - 14
    c.setStrokeColor(colors.HexColor("#CBD5E1"))
    c.setLineWidth(0.8)
    c.line(margin, div_y, page_w - margin, div_y)

    # Employee Summary (Left)
    summary_top = div_y - 24
    c.setFillColor(colors.HexColor("#475569"))
    c.setFont("Helvetica-Bold", 10)
    c.drawString(margin + 6, summary_top, "EMPLOYEE SUMMARY")

    rows = [
        ("Employee Name", employee_name),
        ("Employee ID", employee_id),
        ("Pay Period", pay_period),
        ("Pay Date", pay_date),
    ]
    y_cursor = summary_top - 22
    for label, val in rows:
        c.setFillColor(colors.HexColor("#64748B"))
        c.setFont("Helvetica", 10)
        c.drawString(margin + 6, y_cursor, label)
        c.drawString(margin + 140, y_cursor, ":")
        c.setFillColor(colors.HexColor("#0F172A"))
        c.setFont("Helvetica", 10)
        c.drawString(margin + 154, y_cursor, str(val))
        y_cursor -= 20

    # Net Pay Summary Card (Right)
    gross_earnings = sum((amt for _, amt in earnings), Decimal("0.00"))
    total_deductions = sum((amt for _, amt in deductions), Decimal("0.00"))
    net_pay = gross_earnings - total_deductions

    card_w = 270
    card_h = 118
    card_x = page_w - margin - card_w - 6
    card_y = summary_top - card_h + 10

    c.setStrokeColor(colors.HexColor("#CBD5E1"))
    c.setFillColor(colors.white)
    c.roundRect(card_x, card_y, card_w, card_h, 8, fill=1, stroke=1)

    # Pale green upper area
    upper_h = 62
    c.setFillColor(colors.HexColor("#ECFDF5"))
    c.roundRect(card_x + 1, card_y + card_h - upper_h, card_w - 2, upper_h - 1, 7, fill=1, stroke=0)

    # Green vertical accent line
    c.setStrokeColor(colors.HexColor("#22C55E"))
    c.setLineWidth(2.5)
    c.line(card_x + 18, card_y + card_h - 16, card_x + 18, card_y + card_h - upper_h + 10)

    c.setFillColor(colors.HexColor("#0F172A"))
    c.setFont("Helvetica-Bold", 18)
    c.drawString(card_x + 30, card_y + card_h - 32, format_inr(net_pay))
    c.setFillColor(colors.HexColor("#16A34A"))
    c.setFont("Helvetica", 9.5)
    c.drawString(card_x + 30, card_y + card_h - 48, "Total Net Pay")

    # Dotted divider inside card
    c.setDash(2, 2)
    c.setStrokeColor(colors.HexColor("#CBD5E1"))
    c.setLineWidth(0.8)
    c.line(card_x + 12, card_y + card_h - upper_h, card_x + card_w - 12, card_y + card_h - upper_h)
    c.setDash()

    c.setFillColor(colors.HexColor("#64748B"))
    c.setFont("Helvetica", 9.5)
    c.drawString(card_x + 18, card_y + 32, "Paid Days")
    c.drawString(card_x + 125, card_y + 32, f":  {paid_days}")
    c.drawString(card_x + 18, card_y + 14, "LOP Days")
    c.drawString(card_x + 125, card_y + 14, f":  {lop_days:02d}")

    # Two-Column Earnings & Deductions Container
    max_rows = max(len(earnings), len(deductions), 2)
    row_h = 24
    table_h = 40 + max_rows * row_h + 32
    table_y = card_y - 26 - table_h
    table_w = page_w - 2 * margin - 12
    table_x = margin + 6
    mid_x = table_x + table_w / 2

    c.setStrokeColor(colors.HexColor("#CBD5E1"))
    c.setFillColor(colors.white)
    c.setLineWidth(0.9)
    c.roundRect(table_x, table_y, table_w, table_h, 8, fill=1, stroke=1)

    # Table headers
    hdr_y = table_y + table_h - 24
    c.setFillColor(colors.HexColor("#0F172A"))
    c.setFont("Helvetica-Bold", 9.5)
    c.drawString(table_x + 16, hdr_y, "EARNINGS")
    c.drawRightString(mid_x - 16, hdr_y, "AMOUNT")
    c.drawString(mid_x + 16, hdr_y, "DEDUCTIONS")
    c.drawRightString(table_x + table_w - 16, hdr_y, "AMOUNT")

    c.setDash(2, 2)
    c.setStrokeColor(colors.HexColor("#CBD5E1"))
    c.line(table_x + 12, hdr_y - 10, mid_x - 12, hdr_y - 10)
    c.line(mid_x + 12, hdr_y - 10, table_x + table_w - 12, hdr_y - 10)
    c.setDash()

    # Rows
    cur_y = hdr_y - 28
    for i in range(max_rows):
        if i < len(earnings):
            e_name, e_amt = earnings[i]
            c.setFillColor(colors.HexColor("#1E293B"))
            c.setFont("Helvetica", 9.5)
            c.drawString(table_x + 16, cur_y, e_name)
            c.setFont("Helvetica-Bold", 9.5)
            c.drawRightString(mid_x - 16, cur_y, format_inr(e_amt))
        if i < len(deductions):
            d_name, d_amt = deductions[i]
            c.setFillColor(colors.HexColor("#1E293B"))
            c.setFont("Helvetica", 9.5)
            c.drawString(mid_x + 16, cur_y, d_name)
            c.setFont("Helvetica-Bold", 9.5)
            c.drawRightString(table_x + table_w - 16, cur_y, format_inr(d_amt))
        cur_y -= row_h

    # Subtotals band
    sub_h = 30
    c.setFillColor(colors.HexColor("#F8FAFC"))
    c.roundRect(table_x + 1, table_y + 1, table_w - 2, sub_h, 6, fill=1, stroke=0)
    c.setFillColor(colors.HexColor("#0F172A"))
    c.setFont("Helvetica-Bold", 9.5)
    c.drawString(table_x + 16, table_y + 11, "Gross Earnings")
    c.drawRightString(mid_x - 16, table_y + 11, format_inr(gross_earnings))
    c.drawString(mid_x + 16, table_y + 11, "Total Deductions")
    c.drawRightString(table_x + table_w - 16, table_y + 11, format_inr(total_deductions))

    # Full-width TOTAL NET PAYABLE band
    band_h = 46
    band_y = table_y - 18 - band_h
    c.setStrokeColor(colors.HexColor("#CBD5E1"))
    c.setFillColor(colors.white)
    c.roundRect(table_x, band_y, table_w, band_h, 8, fill=1, stroke=1)

    val_box_w = 150
    c.setFillColor(colors.HexColor("#ECFDF5"))
    c.roundRect(table_x + table_w - val_box_w - 1, band_y + 1, val_box_w, band_h - 2, 7, fill=1, stroke=0)

    c.setFillColor(colors.HexColor("#0F172A"))
    c.setFont("Helvetica-Bold", 10)
    c.drawString(table_x + 16, band_y + 26, "TOTAL NET PAYABLE")
    c.setFillColor(colors.HexColor("#64748B"))
    c.setFont("Helvetica", 8.5)
    c.drawString(table_x + 16, band_y + 12, "Gross Earnings - Total Deductions")

    c.setFillColor(colors.HexColor("#0F172A"))
    c.setFont("Helvetica-Bold", 12)
    c.drawRightString(table_x + table_w - 18, band_y + 18, format_inr(net_pay))

    # Amount In Words (right-aligned)
    words_y = band_y - 22
    c.setFillColor(colors.HexColor("#64748B"))
    c.setFont("Helvetica", 9.5)
    words_str = amount_in_indian_words(net_pay)
    c.drawRightString(table_x + table_w - 4, words_y, f"Amount In Words : {words_str}")

    # Footer
    footer_y = margin + 16
    c.setStrokeColor(colors.HexColor("#E2E8F0"))
    c.line(margin, footer_y + 18, page_w - margin, footer_y + 18)
    c.setFillColor(colors.HexColor("#64748B"))
    c.setFont("Helvetica", 8.5)
    c.drawCentredString(page_w / 2, footer_y, "-- This is a system-generated document. --")

    c.showPage()
    c.save()
    return buf.getvalue()
