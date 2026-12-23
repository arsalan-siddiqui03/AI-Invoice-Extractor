from typing import List
from fastapi import APIRouter, UploadFile, File, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.db.models import Invoice
from app.schemas.invoice import InvoiceCreate, InvoiceResponse, InvoiceUpdate
from app.services.ocr_service import extract_text_from_file
from app.services.llm_service import parse_invoice_with_local_llm

router = APIRouter(prefix="/invoices", tags=["Invoices"])

# Allowed file types (Security aur error prevention ke liye)
ALLOWED_CONTENT_TYPES = ["application/pdf", "image/jpeg", "image/png", "image/webp"]


# 1. UPLOAD & EXTRACT (Bina file save kiye seedha PostgreSQL me save karega)
@router.post("/upload", response_model=InvoiceResponse, status_code=status.HTTP_201_CREATED)
async def upload_and_extract_invoice(
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    # Check karo ki file PDF ya Image hi hai
    if file.content_type not in ALLOWED_CONTENT_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file format: {file.content_type}. Sirf PDF, JPG, PNG, ya WEBP upload karein."
        )

    try:
        # Step 1: File ko disk pe save kiye bina seedha RAM (bytes) me padho
        file_bytes = await file.read()
        if not file_bytes:
            raise HTTPException(status_code=400, detail="Uploaded file khali hai.")

        # Step 2: OCR Service se clean layout text aur pipe-separated tables nikalo
        raw_text = extract_text_from_file(file_bytes, file.content_type)

        # Step 3: Local LLM Service se text ko structured JSON (InvoiceCreate) me badlo
        extracted_data: InvoiceCreate = parse_invoice_with_local_llm(raw_text)

        # Step 4: Pydantic object ko SQLAlchemy Model me convert karke PostgreSQL me save karo
        # mode="json" isliye use kiya hai taaki Decimal values JSONB (line_items) me safely serialize hon
        invoice_dict = extracted_data.model_dump(mode="json")
        new_invoice = Invoice(**invoice_dict)

        db.add(new_invoice)
        db.commit()
        db.refresh(new_invoice)  # PostgreSQL se generated 'id' aur 'created_at' wapas laane ke liye

        return new_invoice

    except ValueError as ve:
        # OCR ya LLM parsing/validation errors
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(ve))
    except RuntimeError as re_err:
        # Local Ollama server down ya timeout error
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(re_err))
    except Exception as e:
        db.rollback()  # Agar DB me save karte waqt koi error aaye toh transaction rollback karo
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Server error: {str(e)}")
    finally:
        await file.close()  # RAM se file stream turant free karo


# 2. GET ALL INVOICES (PostgreSQL se saare saved invoices ki list laane ke liye)
@router.get("/", response_model=List[InvoiceResponse])
def get_all_invoices(skip: int = 0, limit: int = 50, db: Session = Depends(get_db)):
    invoices = db.query(Invoice).order_by(Invoice.created_at.desc()).offset(skip).limit(limit).all()
    return invoices


# 3. GET SINGLE INVOICE BY ID
@router.get("/{invoice_id}", response_model=InvoiceResponse)
def get_invoice(invoice_id: int, db: Session = Depends(get_db)):
    invoice = db.query(Invoice).filter(Invoice.id == invoice_id).first()
    if not invoice:
        raise HTTPException(status_code=404, detail="Invoice nahi mila.")
    return invoice


# 4. UPDATE INVOICE (Agar user frontend se koi extracted value manually theek kare)
@router.patch("/{invoice_id}", response_model=InvoiceResponse)
def update_invoice(invoice_id: int, payload: InvoiceUpdate, db: Session = Depends(get_db)):
    invoice = db.query(Invoice).filter(Invoice.id == invoice_id).first()
    if not invoice:
        raise HTTPException(status_code=404, detail="Invoice nahi mila.")

    # Sirf wahi fields update karo jo user ne bheji hain (exclude_unset=True)
    update_data = payload.model_dump(exclude_unset=True, mode="json")
    for key, value in update_data.items():
        setattr(invoice, key, value)

    db.commit()
    db.refresh(invoice)
    return invoice


# 5. DELETE INVOICE
@router.delete("/{invoice_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_invoice(invoice_id: int, db: Session = Depends(get_db)):
    invoice = db.query(Invoice).filter(Invoice.id == invoice_id).first()
    if not invoice:
        raise HTTPException(status_code=404, detail="Invoice nahi mila.")

    db.delete(invoice)
    db.commit()
    return None
