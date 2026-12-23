from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.db.database import engine, Base
from app.db import models  # Yeh import zaroori hai taaki Base ko saare tables ka pata rahe
from app.api.routes import router as invoice_router

# Lifespan event: Server start aur band hote waqt kya karna hai
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: Live PostgreSQL me automatically tables create karega (agar pehle se nahi bani hain)
    print("PostgreSQL database se connect ho raha hai aur tables check ki ja rahi hain...")
    Base.metadata.create_all(bind=engine)
    print("Database ready hai!")
    yield
    # Shutdown: Server band hote waqt database connections safely close karega
    engine.dispose()
    print("Database connections close ho gaye.")

# FastAPI App initialize karo
app = FastAPI(
    title="AI Invoice Extractor API",
    description="In-memory PDF/Image extraction using pdfplumber + Local LLM & Live PostgreSQL",
    version="1.0.0",
    lifespan=lifespan
)

# CORS Middleware: Taaki aapka Frontend (React, Next.js, Vue, etc.) is API ko call kar sake
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Production me "*" ki jagah apne frontend ka exact URL dalna (e.g., ["http://localhost:3000"])
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Invoice ke saare routes (/invoices/upload, /invoices/, etc.) app me jodo
app.include_router(invoice_router, prefix="/api/v1")

# Health Check Route: Check karne ke liye ki server sahi se chal raha hai ya nahi
@app.get("/", tags=["Health"])
def health_check():
    return {
        "status": "running",
        "message": "Invoice Extractor API live hai! Docs ke liye /docs par jayein."
    }
