from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.lib.utils import ImageReader
import os

def invoice_pdf(output_path, logo_path, company_name, invoice, customer_name, lines, totals, footer_lines):
    c = canvas.Canvas(output_path, pagesize=A4)
    width, height = A4

    if logo_path and os.path.exists(logo_path):
        logo = ImageReader(logo_path)
        c.drawImage(logo, 20*mm, height - 40*mm, width=40*mm, preserveAspectRatio=True, mask='auto')

    c.setFont("Helvetica-Bold", 14)
    c.drawString(130*mm, height - 25*mm, company_name)

    c.setFont("Helvetica-Bold", 20)
    c.drawString(20*mm, height - 50*mm, "INVOICE")
    c.setFont("Helvetica", 12)
    c.drawString(20*mm, height - 60*mm, f"Invoice No: {invoice['number']}")
    c.drawString(20*mm, height - 70*mm, f"Date: {invoice['date']}")

    c.setFont("Helvetica-Bold", 12)
    c.drawString(20*mm, height - 90*mm, "Bill To:")
    c.setFont("Helvetica", 12)
    c.drawString(20*mm, height - 100*mm, customer_name)

    table_top = height - 130*mm
    c.setFillColor(colors.lightgrey)
    c.rect(20*mm, table_top, 170*mm, 10*mm, fill=1)
    c.setFillColor(colors.black)
    c.setFont("Helvetica-Bold", 10)
    c.drawString(22*mm, table_top + 3*mm, "Description")
    c.drawString(110*mm, table_top + 3*mm, "Qty")
    c.drawString(130*mm, table_top + 3*mm, "Unit Price")
    c.drawString(160*mm, table_top + 3*mm, "Total")

    c.setFont("Helvetica", 10)
    row_y = table_top - 10*mm
    for ln in lines:
        c.drawString(22*mm, row_y + 3*mm, ln['description'])
        c.drawString(110*mm, row_y + 3*mm, f"{ln['quantity']}")
        c.drawString(130*mm, row_y + 3*mm, f"{ln['unit_price']:.2f}")
        c.drawString(160*mm, row_y + 3*mm, f"{ln['line_total']:.2f}")
        row_y -= 10*mm

    c.setFont("Helvetica-Bold", 10)
    c.drawString(130*mm, row_y - 10*mm, "Subtotal:")
    c.drawRightString(190*mm, row_y - 10*mm, f"{totals['subtotal']:.2f}")
    c.drawString(130*mm, row_y - 20*mm, f"VAT {totals['vat_rate']}%:")
    c.drawRightString(190*mm, row_y - 20*mm, f"{totals['vat_amount']:.2f}")
    c.drawString(130*mm, row_y - 30*mm, "Total:")
    c.drawRightString(190*mm, row_y - 30*mm, f"{totals['grand_total']:.2f}")

    footer_y = 30*mm
    c.setFont("Helvetica", 9)
    text_obj = c.beginText(20*mm, footer_y)
    for line in footer_lines:
        text_obj.textLine(line)
    c.drawText(text_obj)

    c.showPage()
    c.save()
