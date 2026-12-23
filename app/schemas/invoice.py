from datetime import date, datetime
from decimal import Decimal
from typing import List, Optional
from pydantic import BaseModel, Field, ConfigDict


class InvoiceItemSchema(BaseModel):
    description: str = Field(..., example="Web Development Services")
    quantity: float = Field(default=1.0, gt=0)
    unit_price: Decimal = Field(..., decimal_places=2)
    total_price: Decimal = Field(..., decimal_places=2)


class InvoiceBase(BaseModel):
    invoice_number: str = Field(..., max_length=100, example="INV-2026-001")
    vendor_name: str = Field(..., max_length=255, example="Acme Corp Pvt Ltd")
    vendor_gstin: Optional[str] = Field(None, max_length=20, example="27AABCU9603R1ZM")
    invoice_date: Optional[date] = None
    due_date: Optional[date] = None
    
    subtotal: Optional[Decimal] = Field(default=Decimal("0.00"), decimal_places=2)
    tax_amount: Optional[Decimal] = Field(default=Decimal("0.00"), decimal_places=2)
    total_amount: Decimal = Field(..., decimal_places=2)
    currency: str = Field(default="INR", max_length=10)
    
    line_items: List[InvoiceItemSchema] = Field(default_factory=list)


class InvoiceCreate(InvoiceBase):
    pass


class InvoiceUpdate(BaseModel):
    invoice_number: Optional[str] = None
    vendor_name: Optional[str] = None
    vendor_gstin: Optional[str] = None
    invoice_date: Optional[date] = None
    due_date: Optional[date] = None
    subtotal: Optional[Decimal] = None
    tax_amount: Optional[Decimal] = None
    total_amount: Optional[Decimal] = None
    currency: Optional[str] = None
    line_items: Optional[List[InvoiceItemSchema]] = None
    status: Optional[str] = None


class InvoiceResponse(InvoiceBase):
    id: int
    status: str = "extracted"
    created_at: datetime
    updated_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)
