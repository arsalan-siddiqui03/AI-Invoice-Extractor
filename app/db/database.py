import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from dotenv import load_dotenv

# .env file se environment variables (DATABASE_URL) load karne ke liye
load_dotenv()

# Live PostgreSQL ka URL .env se uthao
DATABASE_URL = os.getenv("DATABASE_URL")

# Agar DATABASE_URL nahi mila toh turant error do taaki baad me confusion na ho
if not DATABASE_URL:
    raise ValueError("DATABASE_URL environment variable set nahi hai! .env file check karo.")

# Kuch cloud platforms (jaise Render/Heroku) 'postgres://' dete hain, 
# par SQLAlchemy ko 'postgresql://' chahiye hota hai, isliye yeh fix lagaya hai:
if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql://", 1)

# Database engine banao
# pool_pre_ping=True bahut zaroori hai live DB ke liye: agar cloud DB idle rehne ki wajah se 
# connection kaat de, toh yeh query chalane se pehle connection check karke naya bana lega
engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True,
    pool_size=5,       # Ek saath 5 active connections ready rakhega
    max_overflow=10    # Traffic badhne par 10 extra connections bana sakta hai
)

# Har API request ke liye alag database session banane ki factory
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Base class jisse humare saare database models (tables) inherit karenge
Base = declarative_base()


# FastAPI Dependency: Har API route me 'db: Session = Depends(get_db)' likh kar DB use karne ke liye
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        # Request khatam hote hi connection safely wapas pool me bhej do (memory leak nahi hoga)
        db.close()
