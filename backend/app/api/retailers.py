from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List

from ..database import get_db
from ..models import Retailer as RetailerModel
from ..schemas import Retailer, RetailerCreate

router = APIRouter()

@router.post("/", response_model=Retailer, status_code=status.HTTP_201_CREATED)
def create_retailer(retailer: RetailerCreate, db: Session = Depends(get_db)):
    db_retailer = db.query(RetailerModel).filter(RetailerModel.name == retailer.name).first()
    if db_retailer:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Retailer with this name already exists",
        )
    db_retailer = RetailerModel(**retailer.dict())
    db.add(db_retailer)
    db.commit()
    db.refresh(db_retailer)
    return db_retailer

@router.get("/", response_model=List[Retailer])
def get_all_retailers(db: Session = Depends(get_db)):
    return db.query(RetailerModel).all()
