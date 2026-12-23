from sqlalchemy import Column, Integer, String, Date, Numeric, DateTime
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.sql import func
from app.db.database import Base


class Invoice(Base):
    # PostgreSQL me is naam se table banegi
    __tablename__ = "invoices"

    # Primary Key: PostgreSQL me yeh automatically SERIAL (auto-increment) ban jayega
    id = Column(Integer, primary_key=True, index=True)

    # Invoice ki basic details (index=True se search fast hoti hai)
    invoice_number = Column(String(100), nullable=False, index=True)
    vendor_name = Column(String(255), nullable=False, index=True)
    vendor_gstin = Column(String(20), nullable=True, index=True)

    # Dates (sirf date chahiye time nahi, isliye Date use kiya hai)
    invoice_date = Column(Date, nullable=True)
    due_date = Column(Date, nullable=True)

    # Paiso ke hisaab ke liye Float ki jagah Numeric(12, 2) best hai (10 digits + 2 decimal places)
    # Isse rounding error kabhi nahi aata
    subtotal = Column(Numeric(12, 2), default=0.00)
    tax_amount = Column(Numeric(12, 2), default=0.00)
    total_amount = Column(Numeric(12, 2), nullable=False)
    currency = Column(String(10), default="INR")

    # PostgreSQL ka special JSONB column: saare line_items (list of dicts) isme save honge
    # SQLite me yeh TEXT hota tha, par PostgreSQL me JSONB se andar ke items par query bhi kar sakte ho
    line_items = Column(JSONB, default=list)

    # Invoice ka status track karne ke liye (jaise: 'extracted', 'verified', 'rejected')
    status = Column(String(50), default="extracted")

    # Timestamps: server_default=func.now() ka matlab PostgreSQL khud current time dalega
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    # Jab bhi row update hogi, PostgreSQL khud updated_at ko naye time se update kar dega
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
