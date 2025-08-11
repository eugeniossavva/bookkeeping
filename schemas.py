from pydantic import BaseModel
from typing import Optional, List

class CompanyIn(BaseModel):
    name: str
    prefix: str
    currency: str = "EUR"

class CompanyOut(CompanyIn):
    id: int

class ContactIn(BaseModel):
    company_id: int
    type: str
    name: str
    email: Optional[str] = None
    phone: Optional[str] = None

class ContactOut(ContactIn):
    id: int

class ProductIn(BaseModel):
    company_id: int
    sku: str
    name: str
    price: float = 0.0
    income_account_code: str = "4000"
    default_tax_code: str = "CY_STANDARD_19"

class ProductOut(ProductIn):
    id: int

class InvoiceLineIn(BaseModel):
    line_no: int
    description: str
    quantity: float
    unit_price: float
    tax_code: str
    income_account_code: str

class InvoiceIn(BaseModel):
    company_id: int
    number: str
    date: str
    due_date: str
    customer_id: int
    currency: str = "EUR"
    status: str = "DRAFT"
    notes: Optional[str] = None
    lines: List[InvoiceLineIn]

class InvoiceOut(BaseModel):
    id: int
    number: str

class PaymentIn(BaseModel):
    company_id: int
    number: str
    date: str
    customer_id: int
    amount: float
    bank_account_code: str
    reference: Optional[str] = None
    allocated_invoice_number: Optional[str] = None

class BillLineIn(BaseModel):
    line_no: int
    description: str
    quantity: float
    unit_price: float
    tax_code: str
    expense_account_code: str

class BillIn(BaseModel):
    company_id: int
    number: str
    date: str
    due_date: str
    vendor_id: int
    currency: str = "EUR"
    status: str = "DRAFT"
    lines: List[BillLineIn]

class BillPaymentIn(BaseModel):
    company_id: int
    number: str
    date: str
    vendor_id: int
    amount: float
    bank_account_code: str
    reference: Optional[str] = None
    allocated_bill_number: Optional[str] = None
