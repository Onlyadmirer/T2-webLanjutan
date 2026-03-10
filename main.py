from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy import create_engine, Column, Integer, String
from sqlalchemy.orm import sessionmaker, Session, declarative_base
from pydantic import BaseModel, ConfigDict
from typing import List

# ==========================================
# 1. SETUP DATABASE (SQLite)
# ==========================================
SQLALCHEMY_DATABASE_URL = "sqlite:///./tugas.db"
# check_same_thread=False diperlukan untuk SQLite di FastAPI
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# ==========================================
# 2. SQLALCHEMY MODELS (Database)
# ==========================================
class ItemDB(Base):
    __tablename__ = "items"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, index=True)
    description = Column(String, index=True, nullable=True)

# Membuat tabel di database
Base.metadata.create_all(bind=engine)

# ==========================================
# 3. PYDANTIC SCHEMAS (Validasi Output/Input)
# ==========================================
class ItemBase(BaseModel):
    name: str
    description: str | None = None

class ItemCreate(ItemBase):
    pass

class ItemResponse(ItemBase):
    id: int
    
    # from_attributes=True menggantikan orm_mode=True di Pydantic v2
    # Ini memastikan Pydantic bisa membaca model dari SQLAlchemy
    model_config = ConfigDict(from_attributes=True) 

# ==========================================
# 4. FASTAPI APP & DEPENDENCIES
# ==========================================
app = FastAPI(title="Tugas FastAPI - Items API")

# Dependency untuk mendapatkan session database
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# ==========================================
# 5. ENDPOINTS
# ==========================================

# Endpoint tambahan untuk mengisi data dummy
@app.post("/items/", response_model=ItemResponse, tags=["Items"])
def create_item(item: ItemCreate, db: Session = Depends(get_db)):
    db_item = ItemDB(**item.model_dump())
    db.add(db_item)
    db.commit()
    db.refresh(db_item)
    return db_item

# --- TUGAS UTAMA ---

@app.get("/items/", response_model=List[ItemResponse], tags=["Items"])
def read_items(skip: int = 0, limit: int = 10, db: Session = Depends(get_db)):
    """
    Mengambil daftar item. Output divalidasi dengan List[ItemResponse].
    """
    items = db.query(ItemDB).offset(skip).limit(limit).all()
    return items

@app.get("/items/{item_id}", response_model=ItemResponse, tags=["Items"])
def read_item(item_id: int, db: Session = Depends(get_db)):
    """
    Mengambil satu item berdasarkan ID. Output divalidasi dengan ItemResponse.
    """
    item = db.query(ItemDB).filter(ItemDB.id == item_id).first()
    if item is None:
        raise HTTPException(status_code=404, detail="Item tidak ditemukan")
    return item