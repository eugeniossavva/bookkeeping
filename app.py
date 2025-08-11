from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.orm import Session
from database import Base, engine, get_db
from models import Company, Contact, Product, Invoice, InvoiceLine, Payment, Bill, BillLine, BillPayment, JournalEntry, JournalLine
from schemas import CompanyIn, CompanyOut, ContactIn, ContactOut, ProductIn, ProductOut, InvoiceIn, InvoiceOut, PaymentIn, BillIn, BillPaymentIn
from typing import List
import os
from pdf import invoice_pdf
from sqlalchemy import text

Base.metadata.create_all(bind=engine)
app = FastAPI(title="Bookkeeping MVP")

@app.get("/")
def root():
    return {"ok": True, "status": "running", "docs": "/docs"}

@app.post("/companies", response_model=CompanyOut)
def create_company(payload: CompanyIn, db: Session = Depends(get_db)):
    comp = Company(name=payload.name, prefix=payload.prefix, currency=payload.currency)
    db.add(comp); db.commit(); db.refresh(comp)
    return comp

@app.get("/companies", response_model=List[CompanyOut])
def list_companies(db: Session = Depends(get_db)):
    return db.query(Company).all()

@app.post("/contacts", response_model=ContactOut)
def create_contact(payload: ContactIn, db: Session = Depends(get_db)):
    c = Contact(**payload.model_dump())
    db.add(c); db.commit(); db.refresh(c)
    return c

@app.post("/products", response_model=ProductOut)
def create_product(payload: ProductIn, db: Session = Depends(get_db)):
    p = Product(**payload.model_dump())
    db.add(p); db.commit(); db.refresh(p)
    return p

@app.post("/invoices", response_model=InvoiceOut)
def create_invoice(payload: InvoiceIn, db: Session = Depends(get_db)):
    inv = Invoice(company_id=payload.company_id, number=payload.number, date=payload.date, due_date=payload.due_date,
                  customer_id=payload.customer_id, currency=payload.currency, status=payload.status, notes=payload.notes)
    db.add(inv); db.commit(); db.refresh(inv)

    subtotal = 0.0; vat_total = 0.0
    for ln in payload.lines:
        line_total = ln.quantity * ln.unit_price
        subtotal += line_total
        if "19" in ln.tax_code: vat_total += line_total * 0.19
        elif "9" in ln.tax_code: vat_total += line_total * 0.09
        elif "5" in ln.tax_code: vat_total += line_total * 0.05
        db.add(InvoiceLine(invoice_id=inv.id, line_no=ln.line_no, description=ln.description, quantity=ln.quantity,
                           unit_price=ln.unit_price, tax_code=ln.tax_code, income_account_code=ln.income_account_code))
    db.commit()

    grand_total = subtotal + vat_total
    je = JournalEntry(company_id=payload.company_id, date=payload.date, memo=f"Invoice {payload.number}")
    db.add(je); db.commit(); db.refresh(je)
    db.add_all([
        JournalLine(entry_id=je.id, account_code="1100", debit=grand_total, credit=0.0, description="Accounts Receivable"),
        JournalLine(entry_id=je.id, account_code=payload.lines[0].income_account_code, debit=0.0, credit=subtotal, description="Revenue"),
        JournalLine(entry_id=je.id, account_code="2200", debit=0.0, credit=vat_total, description="VAT Payable"),
    ]); db.commit()
    return {"id": inv.id, "number": inv.number}

@app.post("/payments")
def record_payment(payload: PaymentIn, db: Session = Depends(get_db)):
    pay = Payment(**payload.model_dump()); db.add(pay); db.commit(); db.refresh(pay)
    je = JournalEntry(company_id=payload.company_id, date=payload.date, memo=f"Payment {payload.number}")
    db.add(je); db.commit(); db.refresh(je)
    db.add_all([
        JournalLine(entry_id=je.id, account_code=payload.bank_account_code, debit=payload.amount, credit=0.0, description="Bank"),
        JournalLine(entry_id=je.id, account_code="1100", debit=0.0, credit=payload.amount, description="A/R"),
    ]); db.commit()
    return {"ok": True}

@app.post("/bills")
def create_bill(payload: BillIn, db: Session = Depends(get_db)):
    bill = Bill(company_id=payload.company_id, number=payload.number, date=payload.date, due_date=payload.due_date,
                vendor_id=payload.vendor_id, currency=payload.currency, status=payload.status)
    db.add(bill); db.commit(); db.refresh(bill)
    subtotal = 0.0; vat = 0.0
    for ln in payload.lines:
        line_total = ln.quantity * ln.unit_price
        subtotal += line_total
        if "19" in ln.tax_code: vat += line_total * 0.19
        elif "9" in ln.tax_code: vat += line_total * 0.09
        elif "5" in ln.tax_code: vat += line_total * 0.05
        db.add(BillLine(bill_id=bill.id, line_no=ln.line_no, description=ln.description, quantity=ln.quantity,
                        unit_price=ln.unit_price, tax_code=ln.tax_code, expense_account_code=ln.expense_account_code))
    db.commit()
    je = JournalEntry(company_id=payload.company_id, date=payload.date, memo=f"Bill {payload.number}")
    db.add(je); db.commit(); db.refresh(je)
    db.add_all([
        JournalLine(entry_id=je.id, account_code=payload.lines[0].expense_account_code, debit=subtotal, credit=0.0, description="Expense"),
        JournalLine(entry_id=je.id, account_code="1200", debit=vat, credit=0.0, description="VAT Receivable"),
        JournalLine(entry_id=je.id, account_code="2000", debit=0.0, credit=subtotal+vat, description="A/P"),
    ]); db.commit()
    return {"id": bill.id, "number": bill.number}

@app.post("/bill-payments")
def pay_bill(payload: BillPaymentIn, db: Session = Depends(get_db)):
    bp = BillPayment(**payload.model_dump()); db.add(bp); db.commit(); db.refresh(bp)
    je = JournalEntry(company_id=payload.company_id, date=payload.date, memo=f"Bill Payment {payload.number}")
    db.add(je); db.commit(); db.refresh(je)
    db.add_all([
        JournalLine(entry_id=je.id, account_code="2000", debit=payload.amount, credit=0.0, description="A/P"),
        JournalLine(entry_id=je.id, account_code=payload.bank_account_code, debit=0.0, credit=payload.amount, description="Bank"),
    ]); db.commit()
    return {"ok": True}

@app.get("/reports/pl/{company_id}")
def profit_and_loss(company_id: int, db: Session = Depends(get_db)):
    inc = db.execute(text("""SELECT account_code, SUM(credit - debit) amt
    FROM journal_lines jl JOIN journal_entries je ON jl.entry_id=je.id
    WHERE je.company_id=:cid AND account_code LIKE '4%'
    GROUP BY account_code"""), {'cid': company_id}).fetchall()
    exp = db.execute(text("""SELECT account_code, SUM(debit - credit) amt
    FROM journal_lines jl JOIN journal_entries je ON jl.entry_id=je.id
    WHERE je.company_id=:cid AND account_code LIKE '5%'
    GROUP BY account_code"""), {'cid': company_id}).fetchall()
    ti = float(sum([r[1] for r in inc])) if inc else 0.0
    te = float(sum([r[1] for r in exp])) if exp else 0.0
    return {"income": {r[0]: float(r[1]) for r in inc}, "expenses": {r[0]: float(r[1]) for r in exp}, "net_profit": ti-te}

@app.get("/invoices/{invoice_number}/pdf")
def invoice_pdf_endpoint(invoice_number: str, db: Session = Depends(get_db)):
    inv = db.query(Invoice).filter(Invoice.number==invoice_number).first()
    if not inv: raise HTTPException(404, "Invoice not found")
    customer = db.query(Contact).get(inv.customer_id)
    lines = db.query(InvoiceLine).filter(InvoiceLine.invoice_id==inv.id).all()
    subtotal = sum([ln.quantity * ln.unit_price for ln in lines])
    vat_rate = 19.0 if any('19' in ln.tax_code for ln in lines) else 0.0
    vat_amount = subtotal * (vat_rate/100.0)
    totals = {"subtotal": subtotal, "vat_rate": vat_rate, "vat_amount": vat_amount, "grand_total": subtotal+vat_amount}
    company = db.query(Company).get(inv.company_id)
    base_dir = os.path.dirname(__file__)
    logo = os.path.join(base_dir, "static", "logos", f"{company.name}.png")
    if not os.path.exists(logo): logo = None
    footer_file = os.path.join(base_dir, "static", "footers", f"{company.name}.txt")
    footer_lines = open(footer_file, "r", encoding="utf-8").read().splitlines() if os.path.exists(footer_file) else []
    out_path = os.path.join(base_dir, f"{invoice_number}.pdf")
    invoice_pdf(out_path, logo, company.name, {"number": inv.number, "date": inv.date},
                customer.name if customer else "", 
                [{"description": ln.description, "quantity": ln.quantity, "unit_price": ln.unit_price, "line_total": ln.quantity*ln.unit_price} for ln in lines],
                totals, footer_lines)
    return {"pdf_path": out_path}
